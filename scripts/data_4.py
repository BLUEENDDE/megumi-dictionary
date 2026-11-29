# -*- coding: utf-8 -*-
# 词条：(词, 词性, 中文释义, 课次[int], 例句印尼语, 例句中文, 语法解释)
# 2026-11-29 补漏：教材印刷体里没有「（词性）」括注的条目，OCR 解析时被粘进上一条释义，
# 从 13 页扫描件逐页核出 17 条，这里的课次取自印刷体括号内的数字。

WORDS = [
    ("toko", "名词", "商店", 3,
     "Toko itu buka dari pagi sampai malam.",
     "那家店从早开到晚。",
     "toko 指零售店铺，量词用 sebuah toko；「在店里」用 di toko，「开店」是 bertoko。"),

    ("SKS", "缩略词", "学分（Satuan Kredit Semester 缩写）", 12,
     "Mahasiswa ini mengambil dua puluh SKS semester ini.",
     "这名学生这学期修二十个学分。",
     "缩略语按字母逐字读；数量词直接前置，不加量词，如 dua puluh SKS。"),

    ("tak usah", "副词短语", "不必，无需", 10,
     "Tak usah khawatir, semuanya sudah beres.",
     "不必担心，一切都办妥了。",
     "tak 是 tidak 的短式，tak usah = tidak usah「不必」，后接动词原形，语气比 jangan 委婉。"),

    ("tak=tidak", "副词", "不", 10,
     "Saya tak tahu masalah itu.",
     "我不知道那件事。",
     "tak 是 tidak 的缩写，多见于口语与固定搭配（tak usah、tak ada）；否定动词或形容词时置于其前。"),

    ("Télkomsel", "名词", "印尼电信（telekomunikasi seluler 缩写）", 10,
     "Kartu Télkomsel mudah dibeli di warung.",
     "Telkomsel 的电话卡在小店就能买到。",
     "专有名词首字母大写；常与 kartu「卡」、pulsa「话费」搭配。"),

    ("terima kasih", "名词短语/客套语", "谢谢", 5,
     "Terima kasih atas bantuannya.",
     "谢谢你的帮助。",
     "terima「接受」+ kasih「恩惠」，固定客套语；感谢程度加深用 terima kasih banyak，答语是 sama-sama。"),

    ("PKL", "缩略词", "街边小贩（pedagang kaki lima 缩写）", 14,
     "Banyak PKL berjualan di pinggir jalan.",
     "很多小贩在路边摆摊。",
     "缩略语按字母读；pedagang「商人」+ kaki lima「五只脚」，源自旧时摊位撑五条腿。"),

    ("Pramuka", "名词", "童子军（Praja Muda Karana 缩写）", 15,
     "Anak saya ikut kegiatan Pramuka setiap Jumat.",
     "我孩子每周五参加童子军活动。",
     "专有名词，指印尼童子军组织；成员称 anggota Pramuka。"),

    ("FBS", "缩略词", "语言艺术系（Fakultas Bahasa dan Seni 缩写）", 11,
     "Dia kuliah di FBS universitas itu.",
     "他在那所大学的语言艺术系读书。",
     "fakultas「学院/系」的缩写；同类还有 FIB（Fakultas Ilmu Budaya）、FKIP（师范）。"),

    ("halo", "叹词", "你好（打招呼、接电话）", 7,
     "Halo, apa kabar?",
     "你好，近来怎么样？",
     "招呼语，比 selamat pagi 等更随意，不受时段限制；接电话也用 halo。"),

    ("per", "数词", "每", 10,
     "Harganya lima ribu rupiah per kilo.",
     "价格是每公斤五千盾。",
     "per 表「每」，后接单位名词，如 per orang、per hari；口语也可用 setiap。"),

    ("gitu=begitu", "副词", "那样，如此", 15,
     "Jangan gitu, nanti dia marah.",
     "别那样，等下他会生气。",
     "gitu 是 begitu 的口语缩略，表「那样」；对应的「这样」是 gini = begini。"),

    ("pertama-tama... kemudian...", "连词", "首先……，然后……", 12,
     "Pertama-tama cuci berasnya, kemudian masak.",
     "先把米洗净，然后再煮。",
     "序次连接词，用于叙述步骤；pertama-tama「首先」+ kemudian「然后」，可与 lalu、setelah itu 换用。"),

    ("tetapi", "连词", "但，但是，可是，却", 7,
     "Dia rajin, tetapi sering lupa.",
     "他很勤奋，但常常忘事。",
     "tetapi 是书面「但是」，口语常用 tapi；与 meskipun 同句时须用 tapi 或 namun，不能直接连 tetapi。"),

    ("kenal-mengenal", "动词重叠", "互相认识", 7,
     "Kita berkenalan dulu, lalu kenal-mengenal.",
     "我们先自我介绍，然后互相认识。",
     "meN- 式相互动词，表「彼此……」，如 tolong-menolong「互相帮助」；词根 kenal「认识」。"),

    ("tumis kangkung", "复合名词", "炒通菜（空心菜）", 13,
     "Ibu memesan tumis kangkung dan nasi putih.",
     "妈妈点了炒通菜和白饭。",
     "菜名按「烹饪法 + 食材」构成：tumis「炒」+ kangkung「空心菜」，同类有 ayam goreng「炸鸡」。"),

    ("di samping", "介词短语", "在……旁边；（连词）除了……", 14,
     "Di samping rumahnya ada taman kecil.",
     "他家旁边有个小花园。",
     "表方位「在……旁边」，引申为「除……之外」；方位义近义于 di sebelah。"),
]
