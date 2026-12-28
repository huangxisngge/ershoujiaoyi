import base64
import uuid
from functools import wraps

from flask import Blueprint, request, render_template, redirect, url_for, session, jsonify
from sqlalchemy import and_, or_

from config import QINIU_URL
from extend import *
from pojo import *
from redis_cache import redis_cache

product_dp = Blueprint("product", __name__, url_prefix="/product", template_folder="../templates/product")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("uid") is None:
            return jsonify({"error": "1", "msg": "请先登录"}), 401
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        uid = session.get("uid")
        user = User.query.get(uid) if uid else None
        if user is None:
            return jsonify({"error": "1", "msg": "请先登录"}), 401
        if user.identity != 1:
            return jsonify({"error": "1", "msg": "没有审核权限"}), 403
        return view(*args, **kwargs)

    return wrapped


@product_dp.route("/search")
def search():
    keyword = request.args.get("q", "").strip()
    min_price = request.args.get("min_price", "").strip()
    max_price = request.args.get("max_price", "").strip()
    condition = request.args.get("condition", "").strip()
    sort = request.args.get("sort", "new")
    page = request.args.get("page", 1, type=int)

    products_query = Product.query.filter(
        Product.is_pass == 2,
        Product.is_sell == 1,
    )
    if keyword:
        products_query = products_query.filter(
            or_(
                Product.pname.contains(keyword),
                Product.pDesc.contains(keyword),
            )
        )
    if min_price:
        try:
            products_query = products_query.filter(Product.new_price >= float(min_price))
        except ValueError:
            min_price = ""
    if max_price:
        try:
            products_query = products_query.filter(Product.new_price <= float(max_price))
        except ValueError:
            max_price = ""
    if condition:
        products_query = products_query.filter(Product.condition_level == condition)

    sort_options = {
        "new": Product.pdate.desc(),
        "price_asc": Product.new_price.asc(),
        "price_desc": Product.new_price.desc(),
        "popular": Product.click_count.desc(),
    }
    products_query = products_query.order_by(sort_options.get(sort, Product.pdate.desc()))
    pagination = products_query.paginate(page=max(page, 1), per_page=16, error_out=False)

    return render_template(
        "search.html",
        products=pagination.items,
        pagination=pagination,
        categories=Category.query.all(),
        keyword=keyword,
        min_price=min_price,
        max_price=max_price,
        condition=condition,
        sort=sort,
    )


def _split_love_users(love_user):
    """product.love_user 以 `uid_uid_` 的形式保存收藏者，这里统一解析。"""
    return [item for item in (love_user or "").split("_") if item]


def _join_love_users(uids):
    return "".join("%s_" % uid for uid in uids)


@product_dp.route("/detail")
def detail():
    is_love = 0
    pid = request.args.get("id")
    my_uid = session.get("uid")
    product = Product.query.get(pid)
    if product is None:
        return redirect(url_for('index'))
    product.click_count = int(product.click_count) + 1
    db.session.commit()
    users = []
    images = product.images.split('@')
    for uid in _split_love_users(product.love_user):
        if uid == my_uid:
            is_love = 1
        user = User.query.get(uid)
        if user is not None:
            users.append(user)
    categorys = Category.query.all()
    postUser = User.query.get(product.uid)
    comments = Comment.query.filter(Comment.pid == pid).order_by(Comment.cdate.desc()).all()
    return render_template("detail_editorial.html", product=product, categorys=categorys, users=users, is_love=is_love,
                           comments=comments, images=images, postUser=postUser)


@product_dp.route("/do_myLove")
def do_myLove():
    flag = request.args.get("flag")
    pid = request.args.get("pid")
    uid = session.get('uid')
    if uid is None:
        return jsonify({"error": "1", "msg": "请先登录"}), 401
    user = User.query.get(uid)
    if user is None:
        return jsonify({"error": "1", "msg": "账号不存在，请重新登录"}), 401
    product = Product.query.get(pid)
    if product is None:
        return jsonify({"error": "1", "msg": "商品不存在"}), 404

    love_users = _split_love_users(product.love_user)
    if str(flag) == '0':
        # 重复点击“收藏”不重复写入
        if uid not in love_users:
            love_users.append(uid)
            product.love_user = _join_love_users(love_users)
            db.session.commit()
    else:
        # 只有确实收藏过才移除，且只移除自己的 uid
        if uid in love_users:
            love_users = [item for item in love_users if item != uid]
            product.love_user = _join_love_users(love_users)
            db.session.commit()
    return jsonify({"img_url": user.img_url, "uid": user.id})


# 添加对该商品的评价

@product_dp.route("/add_comment")
def add_comment():
    pid = request.args.get('pid')
    cid = request.args.get('cid')
    content = request.args.get("content")
    uid = session.get('uid')
    if uid is None:
        return redirect(url_for('index'))
    user = User.query.get(uid)
    id = str(uuid.uuid1()).replace('-', '')
    comment = Comment(id=id, pid=pid, content=content, uid=uid, comment_id=cid)
    db.session.add(comment)
    db.session.commit()
    comment = Comment.query.get(id)
    return jsonify({"img_url": user.img_url, "cdate": str(comment.cdate), "id": id, "username": user.username})


# 删除对此商品的评价
@product_dp.route("/delete_comment")
def delete_comment():
    uid = session.get('uid')
    if uid is None:
        return jsonify({"error": "1", "msg": "请先登录"}), 401
    comment_id = request.args.get("comment_id")
    comment = Comment.query.get(comment_id) if comment_id else None
    if comment is None:
        return jsonify({"error": "1", "msg": "评论不存在或已删除"}), 404

    product = Product.query.get(comment.pid)
    # 与详情页的删除按钮保持一致：评论作者，或该商品的发布者
    if comment.uid != uid and (product is None or product.uid != uid):
        return jsonify({"error": "1", "msg": "没有权限删除这条评论"}), 403

    db.session.delete(comment)
    db.session.commit()
    return jsonify({"error": "0", "msg": "评论已删除"})


@product_dp.route("/add_product", methods=['POST'])
def add_product():
    uid = session.get("uid")
    if uid is None:
        return jsonify({"error": "1", "msg": "请先登录后再发布商品"}), 401
    user = User.query.get(uid)
    if user is None:
        return jsonify({"error": "1", "msg": "账号不存在，请重新登录"}), 401
    if user.verification_status != 2:
        return jsonify({"error": "2", "msg": "发布商品前请先完成校园实名认证"}), 403

    pname = request.form.get("pname", "").strip()
    pDesc = request.form.get("pDesc", "").strip()
    counts_text = request.form.get("counts", "").strip()
    old_price_text = request.form.get("old_price", "").strip()
    new_price_text = request.form.get("new_price", "").strip()
    condition_level = request.form.get("condition_level", "9成新")
    csid = request.form.get("csid", "").strip()

    if len(pname) < 2 or len(pname) > 100:
        return jsonify({"error": "1", "msg": "商品名称需要 2 到 100 个字符"}), 400
    if not pDesc or len(pDesc) > 1000:
        return jsonify({"error": "1", "msg": "请填写商品描述，最多 1000 个字符"}), 400
    if condition_level not in {"全新", "95新", "9成新", "8成新"}:
        return jsonify({"error": "1", "msg": "商品成色不正确"}), 400

    category_second = CategorySecond.query.get(csid) if csid else None
    if category_second is None:
        return jsonify({"error": "1", "msg": "请选择正确的商品分类"}), 400

    try:
        counts = int(counts_text)
        old_price = float(old_price_text)
        new_price = float(new_price_text)
    except (TypeError, ValueError):
        return jsonify({"error": "1", "msg": "商品数量或价格格式不正确"}), 400
    if counts < 1 or counts > 100:
        return jsonify({"error": "1", "msg": "商品数量需要在 1 到 100 之间"}), 400
    if old_price < 0 or new_price <= 0:
        return jsonify({"error": "1", "msg": "商品价格填写不正确"}), 400

    encoded_images = [
        image.strip()
        for image in request.form.get("datas", "").split("@")
        if image.strip()
    ]
    if not encoded_images:
        return jsonify({"error": "1", "msg": "请至少上传一张商品照片"}), 400
    if len(encoded_images) > 4:
        return jsonify({"error": "1", "msg": "最多只能上传 4 张商品照片"}), 400

    image_urls = []
    try:
        for encoded_image in encoded_images:
            image_data = base64.b64decode(encoded_image, validate=True)
            if not image_data:
                raise ValueError("empty image")
            filename = str(uuid.uuid1()).replace("-", "") + ".jpg"
            image_urls.append(qiniu_store.save(image_data, filename=filename))
    except Exception:
        db.session.rollback()
        return jsonify({"error": "1", "msg": "商品照片处理失败，请重新选择图片"}), 400

    product = Product(
        id=str(uuid.uuid1()).replace("-", ""),
        pname=pname,
        pDesc=pDesc,
        counts=counts,
        old_price=old_price,
        new_price=new_price,
        uid=uid,
        images="".join(image_url + "@" for image_url in image_urls),
        head_img=image_urls[0],
        csid=str(csid),
        condition_level=condition_level,
        is_pass=0,
        is_sell=1,
    )
    db.session.add(product)
    db.session.commit()
    redis_cache.delete("productList")
    redis_cache.delete("productList1")
    redis_cache.delete("productList2")
    redis_cache.delete("productList3")
    return jsonify({"error": "0", "msg": "商品已提交审核", "id": product.id})


@product_dp.route("/message_seller", methods=["POST"])
def message_seller():
    uid = session.get("uid")
    if uid is None:
        return jsonify({"status": 401, "msg": "请先登录后再给卖家发消息"}), 401
    sender = User.query.get(uid)
    if sender.verification_status != 2:
        return jsonify({"status": 403, "msg": "联系卖家前请先完成校园实名认证"}), 403

    product_id = request.form.get("product_id", "").strip()
    content = request.form.get("content", "").strip()
    product = Product.query.get(product_id)
    if product is None:
        return jsonify({"status": 404, "msg": "商品不存在或已下架"}), 404
    if product.uid == uid:
        return jsonify({"status": 400, "msg": "不能给自己发送消息"}), 400
    if len(content) < 2:
        return jsonify({"status": 400, "msg": "消息内容太短"}), 400
    if len(content) > 1000:
        return jsonify({"status": 400, "msg": "消息不能超过 1000 个字符"}), 400

    message = Message(
        id=str(uuid.uuid1()).replace("-", ""),
        content=content,
        sender_id=uid,
        receiver_id=product.uid,
        product_id=product.id,
    )
    db.session.add(message)
    db.session.commit()
    return jsonify({
        "status": 200,
        "msg": "消息已发送",
        "message": _serialize_message(message, uid),
    })


def _serialize_message(message, viewer_id):
    return {
        "id": message.id,
        "content": message.content,
        "mine": message.sender_id == viewer_id,
        "time": message.create_time.strftime("%m-%d %H:%M") if message.create_time else "",
        "product_id": message.product_id,
    }


@product_dp.route("/message_thread", methods=["GET"])
def message_thread():
    uid = session.get("uid")
    if uid is None:
        return jsonify({"status": 401, "msg": "请先登录后再查看会话"}), 401
    peer_id = request.args.get("peer_id", "").strip()
    if not peer_id or peer_id == uid:
        return jsonify({"status": 400, "msg": "会话对象无效"}), 400
    peer = User.query.get(peer_id)
    if peer is None:
        return jsonify({"status": 404, "msg": "用户不存在"}), 404

    messages = Message.query.filter(
        or_(
            and_(Message.sender_id == uid, Message.receiver_id == peer_id),
            and_(Message.sender_id == peer_id, Message.receiver_id == uid),
        )
    ).order_by(Message.create_time.asc()).all()

    unread = [m for m in messages if m.receiver_id == uid and m.is_read == 0]
    if unread:
        for message in unread:
            message.is_read = 1
        db.session.commit()

    return jsonify({
        "status": 200,
        "peer": {
            "id": peer.id,
            "username": peer.username,
            "avatar": peer.img_url,
        },
        "messages": [_serialize_message(m, uid) for m in messages],
    })


@product_dp.route("/reply_message", methods=["POST"])
def reply_message():
    uid = session.get("uid")
    if uid is None:
        return jsonify({"status": 401, "msg": "请先登录后再回复消息"}), 401
    sender = User.query.get(uid)
    if sender.verification_status != 2:
        return jsonify({"status": 403, "msg": "回复消息前请先完成校园实名认证"}), 403

    receiver_id = request.form.get("receiver_id", "").strip()
    product_id = request.form.get("product_id", "").strip() or None
    content = request.form.get("content", "").strip()
    receiver = User.query.get(receiver_id) if receiver_id else None
    if receiver is None:
        return jsonify({"status": 404, "msg": "收信用户不存在"}), 404
    if receiver_id == uid:
        return jsonify({"status": 400, "msg": "不能给自己发送消息"}), 400
    if len(content) < 2:
        return jsonify({"status": 400, "msg": "消息内容太短"}), 400
    if len(content) > 1000:
        return jsonify({"status": 400, "msg": "消息不能超过 1000 个字符"}), 400

    message = Message(
        id=str(uuid.uuid1()).replace("-", ""),
        content=content,
        sender_id=uid,
        receiver_id=receiver_id,
        product_id=product_id,
    )
    db.session.add(message)
    db.session.commit()
    return jsonify({
        "status": 200,
        "msg": "回复已发送",
        "message": _serialize_message(message, uid),
    })


@product_dp.route("/addCart", methods=['post'])
def addCart():
    pid = request.form.get("pid")
    count = request.form.get("count")
    product = Product.query.get(pid)
    if product is None:
        return jsonify({'status': "500", 'msg': "商品不存在或已下架"})
    try:
        count = int(count)
    except (TypeError, ValueError):
        return jsonify({'status': "500", 'msg': "购买数量不正确"})
    if count < 1:
        return jsonify({'status': "500", 'msg': "购买数量至少为 1"})
    if product.counts == 0:
        return jsonify({'status': "500", 'msg': "来晚一步，商品已经售完，加入购物车失败"})
    if count > product.counts:
        return jsonify({'status': "500", 'msg': "购买数量超过当前库存"})
    uid = session.get('uid')
    if uid is None:
        return jsonify({'status': "401", 'msg': "请先登录后再加入购物车"}), 401
    user = User.query.get(uid)
    if user.verification_status != 2:
        return jsonify({'status': "403", 'msg': "加入购物车前请先完成校园实名认证"}), 403
    if product.uid == uid:
        return jsonify({'status': "400", 'msg': "不能购买自己发布的商品"}), 400
    if product is not None:
        p_flag = 0
        for shopCart in user.shopcarts:
            if shopCart.pid == pid:
                p_flag = p_flag + 1
                shopCart.count = (shopCart.count + int(count))
                shopCart.subTotal = float(shopCart.count) * product.new_price
                product.counts = product.counts - int(count)
                user.shop_time = datetime.now()
                db.session.commit()

        if len(user.shopcarts) == 0 or 0 == p_flag:
            id = str(uuid.uuid1()).replace('-', '')
            subTotal = product.new_price * float(count)
            shop_cart = ShopCart(id=id, count=count, uid=uid, pid=pid, subTotal=subTotal)
            db.session.add(shop_cart)
            product.counts = product.counts - int(count)
            user.shop_time = datetime.now()
            db.session.commit()
        return jsonify({'status': '200'})
    else:
        return jsonify({'status': '500', "msg": "出现错误"})


@product_dp.route("/buy_now", methods=["POST"])
def buy_now():
    uid = session.get("uid")
    if uid is None:
        return jsonify({"status": 401, "msg": "请先登录后再购买"}), 401
    user = User.query.get(uid)
    if user.verification_status != 2:
        return jsonify({"status": 403, "msg": "确认交易前请先完成校园实名认证"}), 403

    product = Product.query.get(request.form.get("pid", ""))
    if product is None:
        return jsonify({"status": 404, "msg": "商品不存在或已下架"}), 404
    if product.uid == uid:
        return jsonify({"status": 400, "msg": "不能购买自己发布的商品"}), 400

    try:
        count = int(request.form.get("count", "1"))
    except (TypeError, ValueError):
        return jsonify({"status": 400, "msg": "购买数量不正确"}), 400
    if count < 1:
        return jsonify({"status": 400, "msg": "购买数量至少为 1"}), 400
    if product.is_pass != 2 or product.counts < count:
        return jsonify({"status": 400, "msg": "商品库存不足或尚未上架"}), 400

    order = Order(
        id=str(uuid.uuid1()).replace("-", ""),
        user=user,
        name=user.name or user.username,
        phone=user.phone or "",
        addr=user.addr or "",
        total_money=float(count) * float(product.new_price),
    )
    db.session.add(order)
    db.session.flush()

    order_item = OrderItem(
        id=str(uuid.uuid1()).replace("-", ""),
        count=count,
        sub_total=float(count) * float(product.new_price),
        product=product,
        order=order,
    )
    product.counts -= count
    user.shop_time = None
    db.session.add(order_item)
    db.session.commit()
    return jsonify({"status": 200, "oid": order.id})


@product_dp.route("/clear_cart")
def clear_cart():
    uid = session.get('uid')
    user = User.query.get(uid)
    if uid is not None:
        flag = request.args.get('flag')
        if flag is not None:
            if flag == "1":
                clearCart(user)
            else:
                sp_id = request.args.get('sp_id')
                if sp_id is not None:
                    shopCart = ShopCart.query.get(sp_id)
                    if shopCart is not None:
                        if shopCart.pid is not None:
                            product = Product.query.get(shopCart.pid)
                            product.counts = product.counts + shopCart.count
                        db.session.delete(shopCart)
                        db.session.commit()
                        if len(user.shopcarts) == 0:
                            user.shop_time = None
                            db.session.commit()
        else:
            clearCart(user)
    return jsonify()


def clearCart(user):
    for shopCart in user.shopcarts:
        if shopCart.pid is not None:
            product = Product.query.get(shopCart.pid)
            product.counts = product.counts + shopCart.count
        db.session.delete(shopCart)
        db.session.commit()
    user.shop_time = None

    db.session.commit()


@product_dp.route("/find_one")
def find_one():
    id = request.args.get('id')
    products = Product.query.filter(Product.id == id).first()
    product = Product.product_json1(products)
    CS = CategorySecond.query.filter(CategorySecond.id == products.csid).first()
    C = Category.query.filter(Category.id == CS.cid).first()
    category = Category.category_json(C);
    categorySecond = CategorySecond.categorySecond_json(CS)
    return jsonify({"error": '0', "product": product, "category": category, "categorySecond": categorySecond})

    return jsonify({"error": "1"})


# 重新提交
@product_dp.route("/repeat_check", methods=["POST"])
@login_required
def repeat_check():
    uid = session.get("uid")
    pid = request.form.get("pid") or request.args.get("pid")
    product = Product.query.get(pid) if pid else None
    if product is None:
        return jsonify({"error": "1", "msg": "商品不存在"}), 404
    if product.uid != uid:
        return jsonify({"error": "1", "msg": "无权操作该商品"}), 403
    redis_cache.delete("productList")
    redis_cache.delete("productList1")
    redis_cache.delete("productList2")
    product.is_pass = 0
    db.session.commit()
    return jsonify({"error": '0'})


# 通过
@product_dp.route("/passItem", methods=["POST"])
@admin_required
def passItem():
    id = request.form.get("id") or request.args.get("id")
    product = Product.query.get(id) if id else None
    if product is None:
        return jsonify({"error": "1", "msg": "商品不存在"}), 404
    product.is_pass = 2
    db.session.commit()
    redis_cache.delete("productList1")
    redis_cache.delete("productList3")
    return jsonify({"error": '0'})


# 驳回
@product_dp.route("/no_pass", methods=["POST"])
@admin_required
def no_pass():
    id = request.form.get("id") or request.args.get("id")
    product = Product.query.get(id) if id else None
    if product is None:
        return jsonify({"error": "1", "msg": "商品不存在"}), 404
    product.is_pass = 1
    db.session.commit()
    return jsonify({"error": '0'})


@product_dp.route("/change_nums")
def change_nums():
    uid = session.get('uid')
    if uid is None:
        return redirect(url_for('user.login'))
    else:
        user = User.query.get(uid)
        nums = request.args.get('nums')

        sp_id = request.args.get('sp_id')
        shopCart = ShopCart.query.get(sp_id)
        if shopCart.pid is None:
            return jsonify({'error': "1"})
        all_count = shopCart.product.counts + shopCart.count
        if int(nums) > all_count:
            shopCart.count = all_count
            shopCart.subTotal = float(shopCart.count) * shopCart.product.new_price
            shopCart.product.counts = 0

            db.session.commit()
            length = 0
            for shopCart1 in user.shopcarts:
                length += shopCart1.count
            return jsonify({"error": "2", "maxlen": shopCart.count, "max_length": length})
        if shopCart is not None:
            if str.isdigit(nums):
                shopCart.count = int(nums)
                shopCart.subTotal = float(shopCart.count) * shopCart.product.new_price
                shopCart.product.counts = all_count - int(nums)

                db.session.commit()
                length = 0
                for shopCart1 in user.shopcarts:
                    length += shopCart1.count
                return jsonify({"error": '0', "max_length": length})

    return jsonify({"error": "1"})


@product_dp.route("/deleteOrderItem")
def deleteOrderItem():
    uid = session.get('uid')
    if uid is None:
        return redirect(url_for('index'))
    orderItem_id = request.args.get("id")
    flag = request.args.get("flag")
    orderItem = OrderItem.query.get(str(orderItem_id))
    if orderItem is not None:
        order = orderItem.order
        if orderItem.pid is not None:
            product = Product.query.get(orderItem.product.id)
            product.counts += orderItem.count
        db.session.delete(orderItem)
        db.session.commit()
        if len(order.orderItems) == 0:
            db.session.delete(order)
            db.session.commit()
            if flag is None:
                return redirect(url_for('index'))
            else:
                return redirect(url_for('user.userInfo', tab=3))
        db.session.commit()
        if flag is None:
            return redirect(url_for('user.showOrder', oid=order.id))
        else:
            return redirect(url_for('user.userInfo', tab=3))
    return redirect(url_for('index'))


@product_dp.route("/cancelOrder", methods=["GET", "POST"])
def cancelOrder():
    uid = session.get('uid')
    if uid is None:
        return jsonify({"error": "1"})
    order_id = request.form.get("order_id") or request.args.get("order_id")
    order = Order.query.get(str(order_id))
    if order is None:
        return jsonify({"error": "1", "msg": "订单不存在"})

    seller_ids = {
        item.product.uid
        for item in order.orderItems
        if item.product is not None and item.product.uid is not None
    }
    if uid != order.uid and uid not in seller_ids:
        return jsonify({"error": "1", "msg": "你不是该订单的参与方"})
    if order.state == 1:
        return jsonify({"error": "1", "msg": "交易已经完成，不能取消"})
    if order.state == 2:
        return jsonify({"error": "1", "msg": "订单已经取消"})

    for order_item in order.orderItems:
        if order_item.product is not None:
            order_item.product.counts += order_item.count
    order.state = 2
    order.cancelled_by = uid
    order.cancelled_at = datetime.now()
    order.cancel_reason = request.form.get("reason", "").strip()[:255] or "用户取消交易"
    product_id = order.orderItems[0].pid if order.orderItems else None
    for receiver_id in ({order.uid} | seller_ids) - {uid}:
        db.session.add(
            Message(
                id=str(uuid.uuid1()).replace("-", ""),
                content="订单 {} 已取消，原因：{}".format(order.id, order.cancel_reason),
                sender_id=uid,
                receiver_id=receiver_id,
                product_id=product_id,
            )
        )
    db.session.commit()
    return jsonify({"error": "0", "msg": "订单已取消"})


@product_dp.route("/getClassify")
def getClassify():
    pageNum = request.args.get('pageNum')
    cid = request.args.get('cid')
    csid = request.args.get('csid')
    category = None
    categorySecond = None
    if csid is not None:
        categorySecond = CategorySecond.query.get(csid)
    if categorySecond is None or csid is None:
        categorySecond = CategorySecond()
    if cid is not None:
        category = Category.query.get(cid)
    if category is None or cid is None:
        category = Category()
    csids = []
    if pageNum is None or str.isdigit(pageNum) == False:
        pageNum = 1
    else:
        pageNum = int(pageNum) + 1
    if category is not None:
        for categorySecond_One in category.categoryseconds:
            csids.append(str(categorySecond_One.id))
        page_all = Product.query.filter(Product.csid.in_(csids), Product.is_pass == 2).order_by(
            Product.pdate.desc()).paginate(
                page=int(pageNum), per_page=12, error_out=False
            )

    if csid is not None:
        page_all = Product.query.filter(Product.csid == str(csid), Product.is_pass == 2).order_by(
            Product.pdate.desc()).paginate(
                page=int(pageNum), per_page=12, error_out=False
            )
    if categorySecond is None and category is None:
        page_all = Product.query.order_by(
            Product.pdate.desc(), Product.is_pass == 2
        ).paginate(page=int(pageNum), per_page=12, error_out=False)
    categorys = Category.query.all()
    return render_template('classify.html', categorys=categorys, products=page_all.items, currentPage=page_all.page,
                           pages=page_all.pages, categorySecond=categorySecond, category_my=category)


@product_dp.route("/getCategorySecond")
def getCategorySecond():
    cid = request.args.get("cid")
    cs_dicts = []
    categorySeconds = CategorySecond.query.filter(CategorySecond.cid == str(cid)).all()
    for categorySecond in categorySeconds:
        cs_dict = {"csid": categorySecond.id, "csname": categorySecond.csname}
        cs_dicts.append(cs_dict)
    return jsonify(cs_dicts)


@product_dp.route("/deleteProduct", methods=["POST"])
@login_required
def deleteProduct():
    uid = session.get("uid")
    pid = request.form.get("pid") or request.args.get("pid")
    if pid == "" or pid is None:
        return jsonify({'error': '1', "msg": "缺少商品编号"}), 400
    product = Product.query.get(pid)
    if product is None:
        return jsonify({'error': '1', "msg": "商品不存在"}), 404
    if product.uid != uid:
        return jsonify({"error": "1", "msg": "无权操作该商品"}), 403
    shopCart = ShopCart.query.filter(ShopCart.pid == product.id).first()
    if shopCart is not None:
        return jsonify({"error": "1", "msg": "已经被用户加入购物车，不能下架"})
    orderItem = OrderItem.query.filter(OrderItem.pid == product.id).first()
    if orderItem is not None:
        return jsonify({"error": "1", "msg": "已经被用户加入订单列表，不能下架"})
    product.is_pass = 3
    db.session.commit()
    return jsonify({'error': "0"})
