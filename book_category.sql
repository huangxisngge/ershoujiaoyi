-- Add the second-hand book category and a small demo selection.
INSERT IGNORE INTO category (id, cname) VALUES ('8', '二手书');

INSERT IGNORE INTO category_second (id, csname, cid) VALUES
('36', '教材教辅', '8'),
('37', '文学小说', '8'),
('38', '专业书籍', '8'),
('39', '考研资料', '8');

INSERT IGNORE INTO product (
    id, pname, old_price, new_price, images, is_hot, is_sell, pdate,
    click_count, counts, uid, pDesc, love_user, is_pass, head_img, csid,
    condition_level
) VALUES
(
    'book0000000000000000000000000000000001',
    '高等数学（第七版）上册 同济大学数学系',
    49.80, 18.00, '/static/img/products/book-calculus.jpg', 0, 1, NOW(),
    36, 1, '191806a4d29811e89e82b808cfd4f089',
    '同济大学高等数学教材，适合大一课程复习。书内有少量铅笔笔记，封面完整，可当面验书。',
    NULL, 2, '/static/img/products/book-calculus.jpg', '36', '9成新'
),
(
    'book0000000000000000000000000000000002',
    '大学英语综合教程 2 学生用书',
    45.00, 12.00, '/static/img/products/book-english.jpg', 0, 1, NOW(),
    28, 1, '191806a4d29811e89e82b808cfd4f089',
    '大学英语课程教材，重点章节有少量荧光笔标记，其余页面整洁，适合大学英语课程使用。',
    NULL, 2, '/static/img/products/book-english.jpg', '36', '8成新'
),
(
    'book0000000000000000000000000000000003',
    '数据结构（C语言版） 严蔚敏',
    39.00, 20.00, '/static/img/products/book-datastructure.jpg', 0, 1, NOW(),
    42, 1, '191806a4d29811e89e82b808cfd4f089',
    '计算机专业经典教材，包含数据结构基础与 C 语言实现。内页干净，附课程复习笔记。',
    NULL, 2, '/static/img/products/book-datastructure.jpg', '38', '95新'
);
