# -*- coding: utf-8 -*-
"""回归测试：评论删除与商品收藏的权限、存在性校验。

不依赖 MySQL，直接为 blueprint 建一个临时 Flask 应用并使用内存 SQLite。
运行：python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask

from extend import db
from pojo import User, Product, Comment
from blueprint.product import product_dp


class ProductWritePermissionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Flask(__name__)
        cls.app.secret_key = "test"
        cls.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        cls.app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
        db.init_app(cls.app)
        cls.app.register_blueprint(product_dp)

    def setUp(self):
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.drop_all()
        db.create_all()
        db.session.add_all([
            User(id="seller", username="seller", password="x", name="seller",
                 email="seller@example.com"),
            User(id="buyer", username="buyer", password="x", name="buyer",
                 email="buyer@example.com"),
            User(id="other", username="other", password="x", name="other",
                 email="other@example.com"),
            Product(id="p1", pname="bike", old_price=100, new_price=80, counts=1,
                    uid="seller", is_pass=2, is_sell=1, images="a.jpg", pDesc="desc"),
            Comment(id="c1", content="请问还在吗", uid="buyer", pid="p1"),
        ])
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def login(self, uid):
        with self.client.session_transaction() as sess:
            sess["uid"] = uid

    # ---------------- 删除评论 ----------------
    def test_author_can_delete_own_comment(self):
        self.login("buyer")
        resp = self.client.get("/product/delete_comment?comment_id=c1")
        self.assertEqual(resp.status_code, 200)
        self.assertIsNone(Comment.query.get("c1"))

    def test_other_user_cannot_delete_someone_else_comment(self):
        self.login("other")
        resp = self.client.get("/product/delete_comment?comment_id=c1")
        self.assertEqual(resp.status_code, 403)
        self.assertIsNotNone(Comment.query.get("c1"))

    def test_seller_can_delete_comment_under_own_product(self):
        self.login("seller")
        resp = self.client.get("/product/delete_comment?comment_id=c1")
        self.assertEqual(resp.status_code, 200)
        self.assertIsNone(Comment.query.get("c1"))

    def test_delete_missing_comment_returns_404(self):
        self.login("buyer")
        resp = self.client.get("/product/delete_comment?comment_id=not-exist")
        self.assertEqual(resp.status_code, 404)

    def test_delete_comment_requires_login(self):
        resp = self.client.get("/product/delete_comment?comment_id=c1")
        self.assertEqual(resp.status_code, 401)
        self.assertIsNotNone(Comment.query.get("c1"))

    # ---------------- 收藏 ----------------
    def test_favorite_is_idempotent(self):
        self.login("buyer")
        self.client.get("/product/do_myLove?flag=0&pid=p1")
        self.client.get("/product/do_myLove?flag=0&pid=p1")
        self.assertEqual(Product.query.get("p1").love_user, "buyer_")

    def test_unfavorite_only_removes_self(self):
        self.login("other")
        self.client.get("/product/do_myLove?flag=0&pid=p1")
        self.login("buyer")
        self.client.get("/product/do_myLove?flag=0&pid=p1")
        self.client.get("/product/do_myLove?flag=1&pid=p1")
        self.assertEqual(Product.query.get("p1").love_user, "other_")

    def test_favorite_missing_product_returns_404(self):
        self.login("buyer")
        resp = self.client.get("/product/do_myLove?flag=0&pid=not-exist")
        self.assertEqual(resp.status_code, 404)

    def test_favorite_requires_login(self):
        resp = self.client.get("/product/do_myLove?flag=0&pid=p1")
        self.assertEqual(resp.status_code, 401)


if __name__ == "__main__":
    unittest.main()
