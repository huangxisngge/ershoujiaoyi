import base64
import json
import random
import re
import uuid
from datetime import timedelta

from flask import Blueprint, views, render_template, request, jsonify, redirect, url_for, session, abort
from flask_mail import Message as MailMessage
from werkzeug.security import generate_password_hash, check_password_hash

from extend import qiniu_store
from config import QINIU_URL
from mail import send_mail
from pojo import *
from redis_cache import redis_cache

user_dp = Blueprint("user", __name__, url_prefix='/user', template_folder="../templates/user")


def order_seller_ids(order):
    return {
        item.product.uid
        for item in order.orderItems
        if item.product is not None and item.product.uid is not None
    }


def send_trade_notice(receiver_ids, sender_id, content, product_id=None):
    for receiver_id in set(receiver_ids):
        if receiver_id is None or receiver_id == sender_id:
            continue
        db.session.add(
            Message(
                id=str(uuid.uuid1()).replace("-", ""),
                content=content,
                sender_id=sender_id,
                receiver_id=receiver_id,
                product_id=product_id,
            )
        )


def student_profile_from_form(form):
    values = {
        "real_name": form.get("real_name", "").strip(),
        "student_id": form.get("student_id", "").strip(),
        "phone": form.get("phone", "").strip(),
        "college": form.get("college", "").strip(),
        "major": form.get("major", "").strip(),
        "class_name": form.get("class_name", "").strip(),
        "grade": form.get("grade", "").strip(),
    }
    if len(values["real_name"]) < 2 or len(values["real_name"]) > 20:
        return values, "请输入真实的姓名"
    if not re.match(r"^[A-Za-z0-9-]{6,30}$", values["student_id"]):
        return values, "学号格式不正确"
    if not re.match(r"^1\d{10}$", values["phone"]):
        return values, "请输入正确的 11 位手机号"
    if len(values["college"]) < 2 or len(values["college"]) > 100:
        return values, "请填写学院"
    if len(values["major"]) < 2 or len(values["major"]) > 100:
        return values, "请填写专业"
    if len(values["class_name"]) < 2 or len(values["class_name"]) > 100:
        return values, "请填写班级"
    if not re.match(r"^\d{4}级$", values["grade"]):
        return values, "请选择年级"
    return values, None


def profile_duplicate_error(values, current_user_id=None):
    student_query = User.query.filter(User.student_id == values["student_id"])
    phone_query = User.query.filter(
        User.phone == values["phone"],
        User.student_id.isnot(None),
    )
    if current_user_id is not None:
        student_query = student_query.filter(User.id != current_user_id)
        phone_query = phone_query.filter(User.id != current_user_id)
    if student_query.first() is not None:
        return "该学号已经绑定其他账号"
    if phone_query.first() is not None:
        return "该手机号已经绑定其他实名账号"
    return None


@user_dp.route("/verifyIdentity", methods=["POST"])
def verify_identity():
    uid = session.get("uid")
    if uid is None:
        return jsonify({"status": 401, "msg": "请先登录"}), 401

    user = User.query.get(uid)
    values, error = student_profile_from_form(request.form)
    if error:
        return jsonify({"status": 400, "msg": error}), 400
    duplicate_error = profile_duplicate_error(values, current_user_id=uid)
    if duplicate_error:
        return jsonify({"status": 409, "msg": duplicate_error}), 409

    user.real_name = values["real_name"]
    user.student_id = values["student_id"]
    user.phone = values["phone"]
    user.college = values["college"]
    user.major = values["major"]
    user.class_name = values["class_name"]
    user.grade = values["grade"]
    user.verification_status = 1
    user.verified_at = None
    db.session.commit()
    return jsonify({"status": 200, "msg": "实名资料已提交，等待管理员审核"})


class loginUrl(views.MethodView):

    def get(self):
        return render_template('loginUI.html')

    def post(self):
        is_mt = request.form.get("is_mt")
        code = request.form.get("code")
        image = session.get("image")
        if str(code).lower() == str(image).lower():
            email = request.form.get("email")
            password = request.form.get("password")
            user = User.query.filter(User.email == email, User.is_ok == 1).first()

            if user is not None:
                if check_password_hash(user.password, password):
                    session["uid"] = user.id
                    if str(is_mt) == '0':
                        return jsonify({"status": "200"})
                    return redirect(url_for('index'))
            if str(is_mt) == '0':
                return jsonify({"status": "500", "msg": "用户名或密码不正确", "error_pos": "#email_msg"})
            return render_template("loginUI.html", email_msg='用户名或密码不正确')

        else:
            if str(is_mt) == '0':
                return jsonify({"status": "500", "msg": "验证码错误", "error_pos": "#code_msg"})
            return render_template("loginUI.html", code_msg='验证码错误')


user_dp.add_url_rule('/login', endpoint='login', view_func=loginUrl.as_view('login'))


class registerUrl(views.MethodView):

    def get(self):
        return render_template('registerUI.html')

    def post(self):
        code = request.form.get("code")
        email = request.form.get("email", "").strip()
        random_sample_old = redis_cache.get(email)
        if isinstance(random_sample_old, bytes):
            random_sample_old = random_sample_old.decode("utf-8")
        if random_sample_old is None or str(random_sample_old).lower() != str(code).lower():
            return render_template("registerUI.html", msg="邮箱动态码不正确或已过期")

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        addr = request.form.get("addr", "").strip()
        if len(username) < 2 or len(username) > 20:
            return render_template("registerUI.html", msg="用户名需要 2 到 20 个字符")
        if len(password) < 6 or len(password) > 20:
            return render_template("registerUI.html", msg="密码需要 6 到 20 个字符")
        if User.query.filter(User.email == email).first() is not None:
            return render_template("registerUI.html", msg="该邮箱已经注册")

        values, error = student_profile_from_form(request.form)
        if error:
            return render_template("registerUI.html", msg=error)
        duplicate_error = profile_duplicate_error(values)
        if duplicate_error:
            return render_template("registerUI.html", msg=duplicate_error)

        user = User(
            id=str(uuid.uuid1()).replace('-', ''),
            username=username,
            password=generate_password_hash(password),
            email=email,
            name=values["real_name"],
            phone=values["phone"],
            addr=addr,
            real_name=values["real_name"],
            student_id=values["student_id"],
            college=values["college"],
            major=values["major"],
            class_name=values["class_name"],
            grade=values["grade"],
            verification_status=1,
        )
        db.session.add(user)
        db.session.commit()
        redis_cache.delete(email)
        return redirect(url_for('user.login'))


user_dp.add_url_rule('/register', endpoint='register', view_func=registerUrl.as_view('register'))


@user_dp.route("/logout")
def logout():
    uid = session.get('uid')
    if uid is None:
        return redirect(url_for('index'))
    session.pop('uid')
    return redirect(url_for('index'))


@user_dp.route("/sendMail")
def sendMail():
    email = request.args.get("email")
    isEmail = User.query.filter(User.email == email, User.is_ok == 1).first()

    if not isEmail:
        random_sample = random.sample('1234567890abcdefghijklmnopqrstuvwxyz', 4)
        random_sample = ''.join(random_sample)
        redis_cache.set(email, str(random_sample))
        msg = MailMessage(subject="山东大学二手交易平台动态码", recipients=[email])
        msg.html = "<b>山东大学二手交易平台</b><br><b>注册动态码:" \
                   "<font color='red'>" + random_sample + "</font></b>"
        send_mail.send(msg)
        return jsonify({"msg": "", 'status': "200"})
    else:
        return jsonify({"msg": "该邮箱已经注册，一个邮箱只能绑定一个山东大学二手交易账号", 'status': "500"})


@user_dp.route("/about")
def about():
    userList = redis_cache.get('userList')
    if userList is None:
        users = User.query.filter(User.is_ok == 1).order_by(
            User.create_time.desc()).slice(0, 5)
        userList = []
        for user in users:
            user = User.user_json(user)
            userList.append(user)
        json_dumps = json.dumps(userList, ensure_ascii=False)
        print(json_dumps)
        redis_cache.set("userList", json_dumps)
    else:
        userList = userList.decode('utf8')
        userList = json.loads(userList)
        print(userList)
    return render_template("about.html", userList=userList)


@user_dp.route("/userInfo")
def userInfo():
    uid = session.get('uid')
    if uid is None:
        return redirect(url_for('user.login'))
    tab = request.args.get('tab')
    user = User.query.get(uid)
    for shopCart in user.shopcarts:
        if shopCart.pid is None:
            db.session.delete(shopCart)
            db.session.commit()
    for order in user.orders:
        for orderItem in order.orderItems:
            if orderItem.pid is None:
                db.session.delete(orderItem)
                db.session.commit()
        if len(order.orderItems) == 0:
            db.session.delete(order)
            db.session.commit()
    received_messages = Message.query.filter_by(receiver_id=uid).order_by(
        Message.create_time.desc()
    ).all()
    sent_messages = Message.query.filter_by(sender_id=uid).order_by(
        Message.create_time.desc()
    ).all()
    seller_orders = Order.query.join(
        OrderItem, OrderItem.oid == Order.id
    ).join(
        Product, Product.id == OrderItem.pid
    ).filter(
        Product.uid == uid,
        Order.uid != uid,
    ).distinct().order_by(Order.ordertime.desc()).all()
    if str(tab) == "4" and any(message.is_read == 0 for message in received_messages):
        for message in received_messages:
            message.is_read = 1
        db.session.commit()
    return render_template(
        "userInfo.html",
        tab=tab,
        user=user,
        received_messages=received_messages,
        sent_messages=sent_messages,
        seller_orders=seller_orders,
    )


@user_dp.route("/changeHeadImage", methods=['POST'])
def changeHeadImage():
    datas = request.form.get("datas")
    filename = str(uuid.uuid1()).replace("-", "") + ".jpg"
    try:
        img_data = base64.b64decode(datas)
        img_url = qiniu_store.save(img_data, filename=filename)
        uid = session.get('uid')
        user = User.query.get(uid)
        user.img_url = img_url
        db.session.commit()
        return jsonify({"error": '0'})
    except:
        return jsonify({"error": '1'})


@user_dp.route("/post_product", methods=['GET'])
def postProduct():
    uid = request.args.get("uid")
    products = Product.query.filter(Product.uid == uid, Product.is_pass == 2, Product.is_sell == 1).all()
    pd_dicts = []
    for product in products:
        pf_dict = {"id": product.id, "pname": product.pname, "head_img": product.head_img, "new_price": product.new_price}
        pd_dicts.append(pf_dict)
    return jsonify(pd_dicts)


@user_dp.route("/checkPassword", methods=['POST'])
def checkPassword():
    password = request.form.get('password')
    uid = session.get('uid')
    user = User.query.get(uid)
    flag = check_password_hash(user.password, password)

    return jsonify({'flag': flag})


@user_dp.route("/editUserInfo", methods=['POST'])
def editUserInfo():
    uid = session.get('uid')
    if uid is None:
        return jsonify({"error": "1", "msg": "请先登录"}), 401
    user = User.query.get(uid)
    if user is None:
        return jsonify({"error": "1", "msg": "账号不存在，请重新登录"}), 401

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    phone = request.form.get("phone", "").strip()
    addr = request.form.get("addr", "").strip()

    if len(username) < 2 or len(username) > 20:
        return jsonify({"error": "1", "msg": "用户名需要 2 到 20 个字符"}), 400
    if User.query.filter(User.username == username, User.id != uid).first() is not None:
        return jsonify({"error": "1", "msg": "该用户名已被使用"}), 409

    if password != "":
        if len(password) < 6 or len(password) > 20:
            return jsonify({"error": "1", "msg": "密码需要 6 到 20 个字符"}), 400
        user.password = generate_password_hash(password)

    user.username = username
    user.name = username
    user.phone = phone
    user.addr = addr
    db.session.commit()
    return jsonify({"error": "0", "msg": "个人信息修改完成"})


@user_dp.route("/resetPassword")
def resetPassword():
    email = request.args.get('email')
    name = request.args.get('name')
    user = User.query.filter(User.email == email).first()
    if user is None:
        return jsonify({'status': 500, 'msg': '此邮箱无注册记录'})
    else:
        if user.username != name:
            return jsonify({"msg": "主人姓名不对呦~~~", 'status': "500"})
        else:
            random_sample = random.sample('1234567890abcdefghijklmnopqrstuvwxyz', 6)
            random_sample = ''.join(random_sample)
            user.password = generate_password_hash(random_sample)
            db.session.commit()
            msg = MailMessage(subject="山东大学二手交易平台找回密码", recipients=[email])
            msg.html = "<b>山东大学二手交易平台</b><br><b>你的新密码是:" \
                       "<font color='red'>" + random_sample + "</font>，请登录后及时修改密码。</b>"
            send_mail.send(msg)
            return jsonify({"msg": "", 'status': "200"})


@user_dp.route("/provideOrders", methods=['POST'])
def provideOrders():
    uid = session.get('uid')
    if uid is None:
        return redirect(url_for('user.login'))
    user = User.query.get(uid)
    if user.verification_status != 2:
        return jsonify({"error": "2", "msg": "结算订单前请先完成校园实名认证"})
    sp_ids = request.form.get("sp_ids")
    if sp_ids is not None:
        oid = str(uuid.uuid1()).replace('-', '')
        sp_ids = str(sp_ids).split('_')
        cart_items = []
        for sp_id in sp_ids:
            if sp_id is None or len(str(sp_id)) == 0:
                continue
            shop_cart = ShopCart.query.get(str(sp_id))
            if shop_cart is None:
                continue
            if shop_cart.pid is None:
                return redirect(url_for('user.userInfo', tab=1))
            cart_items.append(shop_cart)

        if not cart_items:
            return jsonify({"error": "1", "msg": "请先选择要结算的商品"})

        order = Order(
            id=oid,
            user=user,
            name=user.name or "",
            phone=user.phone or "",
            addr=user.addr or "",
        )
        db.session.add(order)
        db.session.flush()
        all_money = float(0)
        for shop_cart in cart_items:
            all_money += shop_cart.subTotal
            order_item = OrderItem(
                id=shop_cart.id,
                count=shop_cart.count,
                sub_total=shop_cart.subTotal,
                product=shop_cart.product,
            )
            order_item.order = order
            db.session.add(order_item)
            db.session.delete(shop_cart)
        user.shop_time = None
        order.total_money = all_money
        db.session.commit()
        return jsonify({"error": "0", "oid": order.id})
    return jsonify({"error": "1"})


@user_dp.route("/confirmOrder", methods=["POST"])
def confirm_order():
    uid = session.get("uid")
    if uid is None:
        return jsonify({"status": 401, "msg": "请先登录"}), 401
    user = User.query.get(uid)
    if user.verification_status != 2:
        return jsonify({"status": 403, "msg": "确认交易前请先完成校园实名认证"}), 403
    order = Order.query.get(request.form.get("order_id", ""))
    if order is None:
        return jsonify({"status": 404, "msg": "订单不存在"}), 404
    seller_ids = order_seller_ids(order)
    if uid != order.uid and uid not in seller_ids:
        return jsonify({"status": 403, "msg": "你不是该订单的参与方"}), 403
    if order.state == 2:
        return jsonify({"status": 400, "msg": "订单已取消"}), 400
    if order.state == 1:
        return jsonify({"status": 200, "msg": "订单已经完成", "completed": True})

    role = "buyer" if uid == order.uid else "seller"
    confirmation = OrderConfirmation.query.filter_by(
        order_id=order.id, user_id=uid
    ).first()
    if confirmation is None:
        confirmation = OrderConfirmation(
            id=str(uuid.uuid1()).replace("-", ""),
            order_id=order.id,
            user_id=uid,
            role=role,
        )
        db.session.add(confirmation)
        db.session.flush()

    confirmed_user_ids = {
        row.user_id for row in OrderConfirmation.query.filter_by(order_id=order.id).all()
    }
    required_user_ids = {order.uid} | seller_ids
    completed = required_user_ids.issubset(confirmed_user_ids)
    if completed:
        order.state = 1
        order.completed_at = datetime.now()
        product_id = order.orderItems[0].pid if order.orderItems else None
        send_trade_notice(
            required_user_ids,
            uid,
            "订单 {} 已由买卖双方确认，交易完成。".format(order.id),
            product_id,
        )
    else:
        product_id = order.orderItems[0].pid if order.orderItems else None
        send_trade_notice(
            seller_ids if uid == order.uid else [order.uid],
            uid,
            "订单 {} 已由{}确认，等待另一方确认。".format(
                order.id, "买家" if uid == order.uid else "卖家"
            ),
            product_id,
        )
    db.session.commit()

    return jsonify(
        {
            "status": 200,
            "completed": completed,
            "confirmed": len(required_user_ids & confirmed_user_ids),
            "required": len(required_user_ids),
        }
    )


@user_dp.route("/showOrder")
def showOrder():
    oid = request.args.get("oid")
    uid = session.get("uid")
    if uid is None:
        return redirect(url_for('user.login'))
    if oid is not None:
        order = Order.query.get(str(oid))
        if order is None:
            abort(404)
        if uid != order.uid and uid not in order_seller_ids(order):
            abort(403)
        return render_template('order_confirmation.html', order=order)
    abort(404)
