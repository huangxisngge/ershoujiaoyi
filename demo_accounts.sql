-- Demo accounts for buyer/seller and offline order testing. Password: 123456
INSERT IGNORE INTO user (
    id, username, password, name, email, phone, addr, is_ok, img_url,
    create_time, identity, scores, shop_time, real_name, student_id,
    verification_status, verified_at
) VALUES
(
    'user_seller_wang_0000000000000000000001', '王晨',
    'scrypt:32768:8:1$O0CP5BSUEw1KFa1u$79a21f74b05be8a83dbe6de0f1b0010882eb8031e646e63cf4af8bc7f789d10d825e5aa8c413f0ca7073775b4005f56a4c2333b820dce84c7611c0de77f1c54b',
    '王晨', 'seller_wang@example.com', '13000000001', '山东大学中心校区', 1,
    '/static/img/editorial/look-3.jpg', NOW(), 0, 0, NULL, '王晨', 'SDU2024001', 2, NOW()
),
(
    'user_seller_li_00000000000000000000002', '李悦',
    'scrypt:32768:8:1$CC0HknHLfitC9cFS$11a43c132e2c4018f3048770a73dbfef33dcfcd0ac7bccc8de8cd2ca1982f8413ef6246b80e8c1a8e0655c7017e7951ede848f7aadb4e4f3759a5aa83e20fee2',
    '李悦', 'seller_li@example.com', '13000000002', '山东大学趵突泉校区', 1,
    '/static/img/editorial/look-4.jpg', NOW(), 0, 0, NULL, '李悦', 'SDU2024002', 2, NOW()
),
(
    'user_buyer_zhang_000000000000000000003', '张宁',
    'scrypt:32768:8:1$vjURCUixZ4q1xSg6$cb08175a8b5c6061d9c62397046856dbc0d04d71a92879d4739b051fcbd1b78c444e2802f637d7c54e32f95e48fdd1d2d2672e28284bf72bb7f1a9bb3e12f1ae',
    '张宁', 'buyer_zhang@example.com', '13000000003', '山东大学洪家楼校区', 1,
    '/static/img/editorial/look-1.jpg', NOW(), 0, 0, NULL, '张宁', 'SDU2024003', 2, NOW()
),
(
    'user_buyer_chen_000000000000000000004', '陈雨',
    'scrypt:32768:8:1$qiBmcDGwWRDnV9XS$1dc5b1eaa8944fa135c6dc55ba7ca62edc2c4fea3449056bc4795f8366defed8f909b062dec38199fb3cb90aef95320df76b045b653e264c8ea1d6c861f6efe0',
    '陈雨', 'buyer_chen@example.com', '13000000004', '山东大学软件园校区', 1,
    '/static/img/editorial/look-5.jpg', NOW(), 0, 0, NULL, '陈雨', 'SDU2024004', 2, NOW()
),
(
    'user_unverified_lin_00000000000000000001', '林知夏',
    'scrypt:32768:8:1$O0CP5BSUEw1KFa1u$79a21f74b05be8a83dbe6de0f1b0010882eb8031e646e63cf4af8bc7f789d10d825e5aa8c413f0ca7073775b4005f56a4c2333b820dce84c7611c0de77f1c54b',
    '林知夏', 'unverified_lin@example.com', '13000000011', '山东大学中心校区', 1,
    '/static/img/editorial/look-1.jpg', NOW(), 0, 0, NULL, NULL, NULL, 0, NULL
),
(
    'user_unverified_zhou_00000000000000000002', '周然',
    'scrypt:32768:8:1$O0CP5BSUEw1KFa1u$79a21f74b05be8a83dbe6de0f1b0010882eb8031e646e63cf4af8bc7f789d10d825e5aa8c413f0ca7073775b4005f56a4c2333b820dce84c7611c0de77f1c54b',
    '周然', 'unverified_zhou@example.com', '13000000012', '山东大学兴隆山校区', 1,
    '/static/img/editorial/look-2.jpg', NOW(), 0, 0, NULL, NULL, NULL, 0, NULL
),
(
    'user_pending_sun_0000000000000000000003', '孙晓',
    'scrypt:32768:8:1$O0CP5BSUEw1KFa1u$79a21f74b05be8a83dbe6de0f1b0010882eb8031e646e63cf4af8bc7f789d10d825e5aa8c413f0ca7073775b4005f56a4c2333b820dce84c7611c0de77f1c54b',
    '孙晓', 'pending_sun@example.com', '13000000013', '山东大学趵突泉校区', 1,
    '/static/img/editorial/look-3.jpg', NOW(), 0, 0, NULL, '孙晓', 'SDU2024011', 1, NULL
),
(
    'user_pending_guo_0000000000000000000004', '郭宁',
    'scrypt:32768:8:1$O0CP5BSUEw1KFa1u$79a21f74b05be8a83dbe6de0f1b0010882eb8031e646e63cf4af8bc7f789d10d825e5aa8c413f0ca7073775b4005f56a4c2333b820dce84c7611c0de77f1c54b',
    '郭宁', 'pending_guo@example.com', '13000000014', '山东大学软件园校区', 1,
    '/static/img/editorial/look-4.jpg', NOW(), 0, 0, NULL, '郭宁', 'SDU2024012', 1, NULL
);

-- Existing sample and admin accounts are verified in the demo database.
UPDATE user
SET verification_status = 2,
    real_name = COALESCE(real_name, name, username),
    verified_at = COALESCE(verified_at, NOW())
WHERE id NOT LIKE 'user_%';

-- Complete campus profile information for review testing.
UPDATE user SET college = '软件学院', major = '软件工程',
    class_name = '软件工程2024级1班', grade = '2024级'
WHERE email IN ('seller_wang@example.com', 'buyer_chen@example.com');

UPDATE user SET college = '文学院', major = '汉语言文学',
    class_name = '汉语言文学2023级2班', grade = '2023级'
WHERE email = 'seller_li@example.com';

UPDATE user SET college = '经济学院', major = '金融学',
    class_name = '金融学2022级1班', grade = '2022级'
WHERE email = 'buyer_zhang@example.com';

UPDATE user SET college = '计算机科学与技术学院', major = '软件工程',
    class_name = '软件工程2024级1班', grade = '2024级'
WHERE email = 'pending_sun@example.com';

UPDATE user SET college = '管理学院', major = '工商管理',
    class_name = '工商管理2023级2班', grade = '2023级'
WHERE email = 'pending_guo@example.com';

-- Keep the dedicated review-demo accounts in the intended states.
UPDATE user
SET verification_status = 1,
    verified_at = NULL
WHERE email IN ('pending_sun@example.com', 'pending_guo@example.com');

UPDATE user
SET verification_status = 0,
    real_name = NULL,
    student_id = NULL,
    college = NULL,
    major = NULL,
    class_name = NULL,
    grade = NULL,
    verified_at = NULL
WHERE email IN ('unverified_lin@example.com', 'unverified_zhou@example.com');

-- Assign some products to demo sellers so seller-side orders can be tested.
UPDATE product SET uid = 'user_seller_wang_0000000000000000000001'
WHERE id IN (
    '0989b8f6d2a111e8a452b808cfd4f089',
    '0631afe0914211eab7d4acde48001122',
    'fa659a2cd29d11e890a5b808cfd4f089'
);

UPDATE product SET uid = 'user_seller_li_00000000000000000000002'
WHERE id IN (
    '9ccbc7628ea211eaaed5acde48001122',
    'adf6ec2ed29f11e88a64b808cfd4f089',
    'book0000000000000000000000000000000001'
);
