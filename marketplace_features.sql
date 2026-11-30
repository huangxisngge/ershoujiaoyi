-- Condition labels for the demo catalogue.
UPDATE product SET condition_level = '95新' WHERE id IN (
    '0631afe0914211eab7d4acde48001122',
    '0989b8f6d2a111e8a452b808cfd4f089',
    '34d0b7e8d2a111e8ac05b808cfd4f089',
    '484152348e0211eaa870acde48001122',
    'f08252166c4411ea9a1cacde48001122',
    'fbe6d908d29e11e88b6fb808cfd4f089'
);

UPDATE product SET condition_level = '8成新' WHERE id IN (
    '38037514d2a011e89676b808cfd4f089',
    '73336ac8555d11ea8a88acde48001122',
    'b0fe4e328ea011ea9d5eacde48001122',
    'ca7f2450d2a011e8add8b808cfd4f089',
    'fa659a2cd29d11e890a5b808cfd4f089'
);
