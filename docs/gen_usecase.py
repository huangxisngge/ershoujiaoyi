# -*- coding: utf-8 -*-
"""生成"山东大学二手交易平台"系统用例图 (PNG)。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
OUT = BASE / "usecase-diagram.png"

W, H = 2680, 1450

C_BG = (255, 255, 255)
C_BOUND_FILL = (247, 250, 255)
C_BOUND = (43, 58, 85)
C_OVAL_FILL = (232, 240, 252)
C_OVAL_LINE = (59, 91, 146)
C_ACTOR = (31, 45, 61)
C_LINE = (68, 84, 106)
C_TEXT = (26, 37, 48)
C_NOTE_FILL = (255, 249, 231)
C_NOTE_LINE = (214, 162, 65)


def font(size, bold=False):
    path = "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"
    return ImageFont.truetype(path, size)


F_TITLE = font(40, True)
F_BOUND = font(26, True)
F_ACTOR = font(24, True)
F_OVAL = font(20)
F_NOTE = font(19)


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=fnt) <= max_w:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def draw_oval(draw, cx, cy, text):
    w, h = 300, 84
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    draw.ellipse([x0, y0, x1, y1], fill=C_OVAL_FILL, outline=C_OVAL_LINE, width=2)
    lines = wrap(draw, text, F_OVAL, w - 44)
    lh = 25
    total = lh * len(lines)
    ty = cy - total / 2
    for ln in lines:
        tw = draw.textlength(ln, font=F_OVAL)
        draw.text((cx - tw / 2, ty), ln, font=F_OVAL, fill=C_TEXT)
        ty += lh


def draw_actor(draw, x, y, label):
    r = 16
    draw.ellipse([x - r, y - 56, x + r, y - 24], outline=C_ACTOR, width=3)
    draw.line([x, y - 24, x, y + 12], fill=C_ACTOR, width=3)
    draw.line([x - 24, y - 4, x + 24, y - 4], fill=C_ACTOR, width=3)
    draw.line([x, y + 12, x - 22, y + 46], fill=C_ACTOR, width=3)
    draw.line([x, y + 12, x + 22, y + 46], fill=C_ACTOR, width=3)
    tw = draw.textlength(label, font=F_ACTOR)
    draw.text((x - tw / 2, y - 100), label, font=F_ACTOR, fill=C_ACTOR)


def hollow_triangle(draw, start, tip, pointing):
    """泛化关系：空心三角箭头，tip 指向父角色。pointing 为水平方向 'left'/'right'。"""
    L = 20
    if pointing == "right":
        base_c = (tip[0] - L, tip[1])
        b1 = (base_c[0], base_c[1] - 11)
        b2 = (base_c[0], base_c[1] + 11)
    else:
        base_c = (tip[0] + L, tip[1])
        b1 = (base_c[0], base_c[1] - 11)
        b2 = (base_c[0], base_c[1] + 11)
    draw.line([start, base_c], fill=C_LINE, width=2)
    draw.polygon([tip, b1, b2], fill=C_BG, outline=C_LINE)


def main():
    img = Image.new("RGB", (W, H), C_BG)
    draw = ImageDraw.Draw(img)

    # 标题
    title = "山东大学二手交易平台 —— 系统用例图"
    tw = draw.textlength(title, font=F_TITLE)
    draw.text(((W - tw) / 2, 22), title, font=F_TITLE, fill=C_ACTOR)

    # 系统边界
    bx0, by0, bx1, by1 = 380, 285, 2620, 1110
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=18, fill=C_BOUND_FILL,
                           outline=C_BOUND, width=3)
    btitle = "山东大学二手交易平台系统边界"
    btw = draw.textlength(btitle, font=F_BOUND)
    draw.text(((bx0 + bx1 - btw) / 2, by1 - 42), btitle, font=F_BOUND, fill=C_BOUND)

    step = 450
    top_oval = 400
    vstep = 110

    groups = [
        {"name": "游客", "uc": ["浏览与搜索商品", "查看商品详情", "注册账号", "登录", "找回密码"]},
        {"name": "买家", "uc": ["加入购物车", "管理购物车", "立即购买", "结算生成订单", "查看我的订单", "确认/取消订单"]},
        {"name": "实名认证用户", "uc": ["提交实名认证", "编辑个人资料", "收藏商品", "评论与议价", "站内私信联系卖家", "查看消息"]},
        {"name": "卖家", "uc": ["发布商品", "下架商品", "重新提交审核", "处理卖家订单"]},
        {"name": "管理员", "uc": ["审核商品（通过/驳回）", "审核实名认证", "发送审核通知"]},
    ]

    actor_y = 190
    centers = []
    for i, g in enumerate(groups):
        cx = 560 + i * step
        ax = cx - 260
        centers.append((ax, cx))

        # 连接线（从角色足部到每个用例圆左侧）
        for j, text in enumerate(g["uc"]):
            oy = top_oval + j * vstep
            draw.line([(ax, actor_y + 46), (cx - 150, oy)], fill=C_LINE, width=2)

        # 用例
        for j, text in enumerate(g["uc"]):
            draw_oval(draw, cx, top_oval + j * vstep, text)

        # 角色
        draw_actor(draw, ax, actor_y, g["name"])

    # 泛化关系：买家/卖家 -> 用户
    buyer_ax = centers[1][0]
    user_ax = centers[2][0]
    seller_ax = centers[3][0]
    hollow_triangle(draw, (buyer_ax + 24, actor_y), (user_ax - 24, actor_y), "right")
    hollow_triangle(draw, (seller_ax - 24, actor_y), (user_ax + 24, actor_y), "left")

    # 说明
    nx0, ny0, nx1, ny1 = 380, 1150, 2620, 1410
    draw.rounded_rectangle([nx0, ny0, nx1, ny1], radius=12, fill=C_NOTE_FILL,
                           outline=C_NOTE_LINE, width=2)
    notes = [
        "图例说明：",
        "• 空心三角箭头表示泛化关系：买家、卖家均继承“实名认证用户”的账户、实名认证与互动功能。",
        "• 发布商品、加入购物车、结算下单、联系卖家等操作需先通过校园实名认证。",
        "• 交易完成需买卖双方分别确认；任一参与方均可取消未完成订单。",
        "• 管理员对商品和实名认证的审核结果会通过站内消息通知用户。",
    ]
    ty = ny0 + 14
    for i, ln in enumerate(notes):
        f = F_OVAL if i == 0 else F_NOTE
        draw.text((nx0 + 24, ty), ln, font=f, fill=C_TEXT)
        ty += 40

    img.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
