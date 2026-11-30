from flask import Flask, render_template, session, redirect, url_for, request
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import inspect, text
from extend import db, qiniu_store
import json
import os
from datetime import timedelta
from blueprint.user import user_dp
from blueprint.validate_code import validate_code
from mail import send_mail
import config
import datetime
from pojo import *
from redis_cache import redis_cache
from blueprint.product import product_dp

app = Flask(__name__)
app.jinja_env.add_extension('jinja2.ext.loopcontrols')
app.register_blueprint(user_dp)
app.register_blueprint(validate_code)
app.register_blueprint(product_dp)

app.config.from_object(config)
db.init_app(app)
qiniu_store.init_app(app)
send_mail.init_app(app)

with app.app_context():
    db.create_all()

    def ensure_column(table_name, column_name, definition):
        columns = {
            column["name"]
            for column in inspect(db.engine).get_columns(table_name)
        }
        if column_name not in columns:
            with db.engine.begin() as connection:
                connection.execute(
                    text(
                        "ALTER TABLE `{}` ADD COLUMN {} {}".format(
                            table_name, column_name, definition
                        )
                    )
                )

    ensure_column(
        "product",
        "condition_level",
        "VARCHAR(20) NOT NULL DEFAULT '9成新'",
    )
    ensure_column("user", "real_name", "VARCHAR(50) NULL")
    ensure_column("user", "student_id", "VARCHAR(50) NULL")
    ensure_column("user", "college", "VARCHAR(100) NULL")
    ensure_column("user", "major", "VARCHAR(100) NULL")
    ensure_column("user", "class_name", "VARCHAR(100) NULL")
    ensure_column("user", "grade", "VARCHAR(30) NULL")
    ensure_column(
        "user",
        "verification_status",
        "INT NOT NULL DEFAULT 0",
    )
    ensure_column("user", "verified_at", "DATETIME NULL")
    ensure_column("order", "cancelled_by", "VARCHAR(50) NULL")
    ensure_column("order", "cancel_reason", "VARCHAR(255) NULL")
    ensure_column("order", "cancelled_at", "DATETIME NULL")
    ensure_column("order", "completed_at", "DATETIME NULL")


@app.route('/')
def index():
    productList = redis_cache.get('productList')
    productList1 = redis_cache.get('productList1')
    productList2 = redis_cache.get('productList2')
    productList3 = redis_cache.get('productList3')
    category = Category.query.all()
    # 热门产品
    if productList is None:
        products = Product.query.filter(Product.is_sell == 1, Product.is_pass == 2, Product.counts != 0).order_by(
            Product.click_count.desc()).slice(0, 10)
        productList = []
        for product in products:
            product = Product.product_json(product)
            productList.append(product)
        json_dumps = json.dumps(productList, ensure_ascii=False)
        print(json_dumps)
        redis_cache.set("productList", json_dumps)
    else:
        productList = productList.decode('utf8')
        productList = json.loads(productList)
        print(productList)
    # 新产品
    if productList1 is None:
        products = Product.query.filter(Product.is_sell == 1, Product.is_pass == 2, Product.counts != 0).order_by(
            Product.pdate.desc()).slice(0, 10)
        productList1 = []
        for product in products:
            product = Product.product_json(product)
            productList1.append(product)
        json_dumps = json.dumps(productList1, ensure_ascii=False)
        print(json_dumps)
        redis_cache.set("productList1", json_dumps)
    else:
        productList1 = productList1.decode('utf8')
        productList1 = json.loads(productList1)
        print(productList1)
    # 轮播图商品
    if productList2 is None:
        products = Product.query.filter(Product.is_hot == 2, Product.is_sell == 1, Product.is_pass == 2, Product.counts != 0).order_by(
            Product.pdate.desc()).slice(0, 3)
        productList2 = []
        for product in products:
            product = Product.product_json(product)
            productList2.append(product)
        json_dumps = json.dumps(productList2, ensure_ascii=False)
        print(json_dumps)
        redis_cache.set("productList2", json_dumps)
    else:
        productList2 = productList2.decode('utf8')
        productList2 = json.loads(productList2)
        print(productList2)
    # 最低价商品
    if productList3 is None:
        products = Product.query.filter(Product.is_sell == 1, Product.is_pass == 2, Product.counts != 0).order_by(
            Product.new_price.asc()).slice(0, 6)
        productList3 = []
        for product in products:
            product = Product.product_json(product)
            productList3.append(product)
        json_dumps = json.dumps(productList3, ensure_ascii=False)
        print(json_dumps)
        redis_cache.set("productList3", json_dumps)
    else:
        productList3 = productList3.decode('utf8')
        productList3 = json.loads(productList3)
        print(productList3)
    return render_template('user/index.html', hot_products=productList, new_products=productList1,
                           extend_products=productList2, comment_products=productList3, categorys=category)


@app.route("/admin")
def adminProducts():
    uid = session.get("uid")
    if uid is not None:
        user = User.query.get(uid)
        if user.identity == 1:
            products = Product.query.filter(Product.is_pass == 0).order_by(
                Product.pdate.desc())
            productList = []
            for product in products:
                product = Product.product_json2(product)
                productList.append(product)
            pending_users = User.query.filter_by(verification_status=1).order_by(
                User.create_time.desc()
            ).all()
            return render_template(
                'admin/list.html',
                productList=productList,
                pending_users=pending_users,
            )

    return render_template('loginUI.html')


@app.route("/admin/identity/<user_id>/<action>", methods=["POST"])
def review_identity(user_id, action):
    admin_id = session.get("uid")
    admin = User.query.get(admin_id) if admin_id else None
    if admin is None or admin.identity != 1:
        return redirect(url_for("user.login"))
    if action not in {"approve", "reject"}:
        return "Unsupported action", 400

    user = User.query.get(user_id)
    if user is None:
        return "User not found", 404
    if action == "approve":
        user.verification_status = 2
        user.verified_at = datetime.now()
        notice = "你的校园实名认证已经通过审核，现在可以发布商品和进行交易。"
    else:
        user.verification_status = 3
        user.verified_at = None
        notice = "你的校园实名认证未通过，请检查姓名、学号和手机号后重新提交。"
    db.session.add(
        Message(
            id=str(datetime.now().timestamp()).replace(".", "") + user.id[:12],
            content=notice,
            sender_id=admin.id,
            receiver_id=user.id,
            product_id=None,
        )
    )
    db.session.commit()
    return redirect(url_for("adminProducts") + "#identity-review")


@app.context_processor
def my_context_processor():
    category_all = Category.query.all()
    categoryList = redis_cache.get('categoryList')
    if categoryList is None:
        categorys = Category.query.all()
        categoryList = []
        for category in categorys:
            category = Category.category_json(category)
            categoryList.append(category)
        json_dumps = json.dumps(categoryList, ensure_ascii=False)
        print(json_dumps)
        redis_cache.set("categoryList", json_dumps)
    else:
        categoryList = categoryList.decode('utf8')
        categoryList = json.loads(categoryList)
        print(categoryList)
    uid = session.get("uid")
    last_time = ""
    if uid is not None:
        user = User.query.get(uid)
        if user.shop_time is not None:
            shop_time = user.shop_time
            offset = timedelta(minutes=20)
            result_time = (shop_time + offset) - datetime.now()
            if result_time.days < 0:
                for shopCart in user.shopcarts:
                    product = Product.query.get(shopCart.pid)
                    product.counts = product.counts + shopCart.count
                    db.session.delete(shopCart)
                    db.session.commit()
                user.shop_time is None
                db.session.commit()
                last_time = ""
            else:
                m, s = divmod(result_time.seconds, 60)
                last_time = "" + str(m) + ":" + str(s)
        length = 0
        for shopCart in user.shopcarts:
            length += shopCart.count

        unread_message_count = Message.query.filter_by(
            receiver_id=uid, is_read=0
        ).count()
        pending_review_count = 0
        if user.identity == 1:
            pending_review_count = (
                Product.query.filter(Product.is_pass == 0).count()
                + User.query.filter(User.verification_status == 1).count()
            )
        return {"uid": uid, "username": user.username, 'user_img': user.img_url, "categorys": categoryList,
                "category_all": category_all, "last_time": last_time, "length": length, "user": user,
                "unread_message_count": unread_message_count,
                "pending_review_count": pending_review_count}
    else:
        return {"categorys": categoryList, "category_all": category_all, "uid": "", "length": "0",
                "unread_message_count": 0, "pending_review_count": 0}


def hot_product():
    with app.app_context():
        redis_cache.delete('productList')
        products = Product.query.filter(Product.is_sell == 1, Product.is_pass == 2).order_by(
            Product.click_count.desc()).slice(0, 10)
        productList = []
        for product in products:
            product = Product.product_json(product)
            productList.append(product)
        json_dumps = json.dumps(productList, ensure_ascii=False)
        print(json_dumps)
        redis_cache.set("productList", json_dumps)


def clear_redis():
    redis_cache.delete("userList")
    redis_cache.delete("productList1")
    redis_cache.delete("productList3")


@app.errorhandler(404)
def not_foundPage(error):
    return render_template(
        'error.html',
        code=404,
        title='页面或订单不存在',
        message='这个页面可能已被删除、链接有误，或者订单已经失效。',
    ), 404


@app.errorhandler(403)
def forbidden_page(error):
    return render_template(
        'error.html',
        code=403,
        title='没有访问权限',
        message='当前账号不是该订单的买家或卖家，无法查看这笔交易。',
    ), 403


def start_scheduler():
    scheduler = BackgroundScheduler(daemon=True)
    # 1个小时更新热门商品
    scheduler.add_job(hot_product, 'interval', seconds=1 * 60 * 60, id='hot_product')
    scheduler.add_job(clear_redis, 'interval', seconds=30 * 60, id='clear_redis')
    scheduler.start()
    return scheduler


if __name__ == '__main__':
    start_scheduler()
    app.run(
        host=os.getenv('FLASK_RUN_HOST', '127.0.0.1'),
        port=int(os.getenv('FLASK_RUN_PORT', '5000')),
        debug=app.config['DEBUG'],
        use_reloader=False,
    )
