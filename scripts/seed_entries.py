#!/usr/bin/env python3
"""
一次性初始化 21 个标准词条到 data/<category_dir>/<ID>-<slug>.md
用法:
  python3 scripts/seed_entries.py          # 跳过已存在文件（安全模式）
  python3 scripts/seed_entries.py --force  # 强制覆盖同名文件
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

CAT_DIRS = {
    "ANI": "01-animal",
    "UNI": "02-uniform",
    "SWM": "03-swimwear",
    "LIN": "04-lingerie",
    "FAN": "05-fantasy",
    "BND": "06-bondage",
    "TRD": "07-trend",
}

ENTRIES = [
    # ---------- ANI: 动物拟态与看板娘 ----------
    {
        "id": "ANI-01", "slug": "classic-bunny",
        "name_zh": "经典兔女郎", "name_ja": "バニーガール", "name_en": "Classic Bunny Girl",
        "aliases": ["兔女郎", "赌场兔女郎"], "category": "ANI", "subtype": "招牌看板娘",
        "exposure_level": 3, "rating": 5,
        "tags_cut": ["cut.highleg", "cut.strapless", "cut.backless"],
        "tags_material": ["mat.pvc", "mat.satin"],
        "tags_accessory": ["acc.bunny_ears", "acc.bowtie", "acc.wrist_cuffs", "acc.fishnets"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["playboy_bunny", "bunny_ears", "bowtie", "wrist_cuffs", "fishnet_pantyhose", "highleg"],
        "common_palettes": ["黑+白", "酒红+金", "纯白+黑"],
        "character_archetypes": ["御姐", "高傲/大小姐", "反差萌"],
        "summary": "高开叉抹胸连体紧身衣搭配标志性兔耳、领结、假袖口与网袜，最具辨识度的经典符号。",
        "anatomy": "紧身抹胸连体衣（Leotard）塑造倒三角腰臀比；颈部领结与腕部假袖口建立礼服感锚点。",
        "visual": "漆皮或缎面的强高光集中于胸腹与髋骨曲率处；渔网袜菱形网格在大腿曲面产生拉伸。",
    },
    {
        "id": "ANI-02", "slug": "reverse-bunny",
        "name_zh": "逆兔女郎", "name_ja": "逆バニー", "name_en": "Reverse Bunny Suit",
        "aliases": ["反转兔女郎", "镂空兔女郎"], "category": "ANI", "subtype": "兔女郎变体",
        "exposure_level": 5, "rating": 5,
        "tags_cut": ["cut.highleg", "cut.backless", "cut.strapless", "cut.sideboob"],
        "tags_material": ["mat.pvc", "mat.fishnet"],
        "tags_accessory": ["acc.bunny_ears", "acc.bowtie", "acc.wrist_cuffs", "acc.fishnets"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["reverse_bunny_suit", "bunny_ears", "bowtie", "wrist_cuffs", "fishnet_pantyhose", "highleg"],
        "common_palettes": ["黑+白", "酒红+白", "纯白+金"],
        "character_archetypes": ["高傲/大小姐", "反差萌", "挑逗系"],
        "summary": "对经典兔女郎遮挡区做拓扑反转，保留全部符号配饰，以极简遮挡制造强烈反差。",
        "anatomy": "保留兔耳、领结、假袖口、圆球尾与网袜；躯干主体布料大幅缩减为极简贴片或细带。",
        "visual": "饰品（颈、腕、腿）高密度与躯干低遮挡形成对比，视觉焦点自然收束于面部与中轴线。",
    },
    {
        "id": "ANI-03", "slug": "cow-print-bikini",
        "name_zh": "奶牛比基尼", "name_ja": "牛柄ビキニ", "name_en": "Cow Print Bikini",
        "aliases": ["乳牛纹泳装"], "category": "ANI", "subtype": "花纹主题比基尼",
        "exposure_level": 4, "rating": 4,
        "tags_cut": ["cut.halterneck", "cut.highleg"],
        "tags_material": ["mat.satin"],
        "tags_accessory": ["acc.choker", "acc.bell"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["cow_print", "bikini", "cow_ears", "bell", "choker", "cow_horns"],
        "common_palettes": ["黑白斑纹+粉", "黑白斑纹+金铃铛"],
        "character_archetypes": ["丰满/成熟", "天然呆", "元气系"],
        "summary": "黑白不规则乳牛斑纹搭配项圈铃铛，常见于主题活动或丰满体型角色造型。",
        "anatomy": "三角比基尼结合挂脖细带；颈部金属铃铛项圈强化主题辨识度。",
        "visual": "不规则黑斑随身体曲面起伏产生透视压缩，能直观强化立体体积感。",
    },
    # ---------- UNI: 制服与职业改编 ----------
    {
        "id": "UNI-01", "slug": "french-maid",
        "name_zh": "法式情趣女仆", "name_ja": "フレンチメイド", "name_en": "French Maid",
        "aliases": ["短裙女仆", "蕾丝女仆"], "category": "UNI", "subtype": "女仆变体",
        "exposure_level": 3, "rating": 5,
        "tags_cut": ["cut.backless", "cut.keyhole"],
        "tags_material": ["mat.lace", "mat.sheer", "mat.satin"],
        "tags_accessory": ["acc.garter", "acc.thighhighs", "acc.choker"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["french_maid", "maid_headdress", "apron", "garter_belt", "thighhighs"],
        "common_palettes": ["黑+白", "藏青+白", "纯白"],
        "character_archetypes": ["侍奉系", "反差萌", "傲娇"],
        "summary": "在黑白女仆符号基础上缩短裙长并融入蕾丝、透视围裙与吊袜带的轻量情趣改款。",
        "anatomy": "喀秋莎蕾丝头饰、荷叶边围裙、高腰短裙与吊袜带过膝袜构成完整层次。",
        "visual": "多层蕾丝边缘形成繁复剪影，与大腿光滑皮肤及吊袜带勒痕形成松紧对比。",
    },
    {
        "id": "UNI-02", "slug": "naked-apron",
        "name_zh": "裸体围裙", "name_ja": "裸エプロン", "name_en": "Naked Apron",
        "aliases": ["仅围裙"], "category": "UNI", "subtype": "居家幻想",
        "exposure_level": 5, "rating": 4,
        "tags_cut": ["cut.backless", "cut.sideboob", "cut.halterneck"],
        "tags_material": ["mat.lace"],
        "tags_accessory": [],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["naked_apron", "frilled_apron", "backless", "sideboob"],
        "common_palettes": ["纯白", "淡粉", "格子纹"],
        "character_archetypes": ["新婚/居家", "温柔系", "天然系"],
        "summary": "仅穿戴单层围裙而无内搭，依靠侧面与背面的系带结构营造留白张力。",
        "anatomy": "颈后与腰后蝴蝶结系带是唯一支撑点，侧面大面积敞开。",
        "visual": "45° 侧视图与背面系带视角表现力最强，布料随站姿自然垂坠遮挡。",
    },
    {
        "id": "UNI-03", "slug": "nurse-uniform",
        "name_zh": "情趣护士服", "name_ja": "ナース服", "name_en": "Nurse Uniform",
        "aliases": ["修身护士装"], "category": "UNI", "subtype": "医疗职业改编",
        "exposure_level": 2, "rating": 4,
        "tags_cut": ["cut.front_zip", "cut.highleg"],
        "tags_material": ["mat.pvc", "mat.satin"],
        "tags_accessory": ["acc.garter", "acc.thighhighs"],
        "tags_state": ["st.unzipped"],
        "danbooru_tags": ["nurse", "nurse_cap", "front_zipper", "white_thighhighs", "garter_belt"],
        "common_palettes": ["纯白+红", "淡粉+白", "黑+红"],
        "character_archetypes": ["温柔/治愈", "大姐姐", "腹黑"],
        "summary": "贴身前拉链或前排扣短裙，强调洁净职业符号与局部拉开时的反差。",
        "anatomy": "护士帽十字徽章、收腰修身裙身、白丝吊带袜构成标准三件套。",
        "visual": "纯白面料上柔和灰蓝阴影是塑形关键，前拉链开口形成纵向视觉引导。",
    },
    {
        "id": "UNI-04", "slug": "nun-outfit",
        "name_zh": "魔改修女服", "name_ja": "シスター / 修道女", "name_en": "Altered Nun Habit",
        "aliases": ["高开叉修女", "镂空修女"], "category": "UNI", "subtype": "宗教符号反差",
        "exposure_level": 3, "rating": 5,
        "tags_cut": ["cut.keyhole", "cut.highleg", "cut.sideboob"],
        "tags_material": ["mat.sheer", "mat.lace", "mat.pvc"],
        "tags_accessory": ["acc.choker", "acc.garter", "acc.pantyhose"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["nun", "habit", "cross", "high_slit", "keyhole_cutout", "black_pantyhose"],
        "common_palettes": ["黑+白+金", "纯白+金"],
        "character_archetypes": ["禁欲系", "圣洁/反差", "神秘系"],
        "summary": "保留头纱与十字架等庄重宗教元素，通过胸口镂空与高开叉长袍制造禁欲反差。",
        "anatomy": "黑白头纱（Veil）、领部白围领与胸前金属十字吊坠是不可缺失的识别锚点。",
        "visual": "大面积沉重黑色与局部高亮度肌肤、金色金属配饰形成强烈明暗对比。",
    },
    {
        "id": "UNI-05", "slug": "office-lady",
        "name_zh": "OL 秘书职业装", "name_ja": "オフィスレディ", "name_en": "Office Lady",
        "aliases": ["紧身套裙", "黑丝秘书"], "category": "UNI", "subtype": "职场反差",
        "exposure_level": 1, "rating": 5,
        "tags_cut": ["cut.highleg"],
        "tags_material": ["mat.sheer", "mat.satin"],
        "tags_accessory": ["acc.pantyhose"],
        "tags_state": ["st.disheveled", "st.torn"],
        "danbooru_tags": ["office_lady", "pencil_skirt", "white_shirt", "black_pantyhose", "glasses"],
        "common_palettes": ["白衬衫+黑裙", "白衬衫+藏青裙"],
        "character_archetypes": ["干练御姐", "上司/前辈", "眼镜娘"],
        "summary": "极度克制的日常职场装束，核心张力来自贴身剪裁、微透面料与着装凌乱状态。",
        "anatomy": "修身白衬衫、高腰包臀窄裙（Pencil Skirt）与连裤黑丝。",
        "visual": "裙摆与衬衫纽扣处的张力褶皱、黑丝边缘高光渐变是核心质感表达。",
    },
    {
        "id": "UNI-06", "slug": "china-dress",
        "name_zh": "高开叉旗袍", "name_ja": "チャイナドレス", "name_en": "China Dress / Qipao",
        "aliases": ["中华风", "镂空旗袍"], "category": "UNI", "subtype": "东方传统改编",
        "exposure_level": 3, "rating": 5,
        "tags_cut": ["cut.highleg", "cut.keyhole", "cut.halterneck", "cut.backless"],
        "tags_material": ["mat.satin", "mat.lace", "mat.pvc"],
        "tags_accessory": ["acc.thighhighs", "acc.opera_gloves"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["china_dress", "qipao", "high_slit", "keyhole_cutout", "sleeveless"],
        "common_palettes": ["酒红+金", "墨黑+金", "青花白+蓝"],
        "character_archetypes": ["高傲御姐", "异域风", "优雅"],
        "summary": "立领盘扣与及腰高开叉构成的修身长裙，常见水滴镂空或漆皮化变体。",
        "anatomy": "立领斜襟盘扣固定上半身，两侧开叉高度直接决定腿部曲线暴露比例。",
        "visual": "丝绸缎面提花纹样随胸腰曲面自然流动，高开叉摆片动态极富韵律。",
    },
    # ---------- SWM: 泳装与极简布料 ----------
    {
        "id": "SWM-01", "slug": "micro-bikini",
        "name_zh": "微型比基尼", "name_ja": "マイクロビキニ", "name_en": "Micro Bikini",
        "aliases": ["极小比基尼"], "category": "SWM", "subtype": "极简泳装",
        "exposure_level": 5, "rating": 4,
        "tags_cut": ["cut.halterneck", "cut.highleg"],
        "tags_material": ["mat.satin", "mat.pvc"],
        "tags_accessory": [],
        "tags_state": ["st.intact", "st.wet"],
        "danbooru_tags": ["micro_bikini", "string_bikini", "halterneck"],
        "common_palettes": ["纯白", "亮黑", "荧光粉", "金属银"],
        "character_archetypes": ["辣妹系", "反差萌", "大胆"],
        "summary": "上下布料面积压缩至极限的系带比基尼，强调纤细绑定感与大面积肤色留白。",
        "anatomy": "极小三角布片配合细绳颈带、背带与胯侧系结。",
        "visual": "细绳对皮肤的轻微压痕与湿水后的局部半透是常见表现手法。",
    },
    {
        "id": "SWM-02", "slug": "slingshot-swimsuit",
        "name_zh": "弹弓泳装（V字泳装）", "name_ja": "スリングショット水着", "name_en": "Slingshot Swimsuit",
        "aliases": ["V字泳衣"], "category": "SWM", "subtype": "极简连体",
        "exposure_level": 5, "rating": 4,
        "tags_cut": ["cut.highleg", "cut.sideboob", "cut.backless"],
        "tags_material": ["mat.pvc", "mat.satin"],
        "tags_accessory": [],
        "tags_state": ["st.intact", "st.wet"],
        "danbooru_tags": ["slingshot_swimsuit", "highleg", "sideboob", "backless"],
        "common_palettes": ["纯白", "纯黑", "亮黄"],
        "character_archetypes": ["自信/辣妹", "挑战型"],
        "summary": "仅由两条自裆部向上经胸前绕肩的 V 字窄布带组成，无横向围带结构。",
        "anatomy": "弹性布带依靠纵向拉伸张力贴合躯干，两侧完全无遮挡。",
        "visual": "极强的几何对称性与拉伸感，能最大化突出躯干纵向比例。",
    },
    {
        "id": "SWM-03", "slug": "o-ring-bikini",
        "name_zh": "O环金属比基尼", "name_ja": "Oリングビキニ", "name_en": "O-Ring Bikini",
        "aliases": ["圆环泳装"], "category": "SWM", "subtype": "五金结构泳装",
        "exposure_level": 4, "rating": 4,
        "tags_cut": ["cut.o_ring", "cut.halterneck", "cut.highleg"],
        "tags_material": ["mat.pvc", "mat.leather"],
        "tags_accessory": ["acc.choker"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["o-ring_bikini", "o-ring", "bikini", "metal_ring"],
        "common_palettes": ["黑+银环", "红+金环", "白+金环"],
        "character_archetypes": ["酷系", "朋克风", "御姐"],
        "summary": "胸前与胯侧采用金属圆环衔接布料，兼具泳装清爽感与轻微束缚感。",
        "anatomy": "金属圆环作为受力节点，连接多条呈放射状分散的窄布片。",
        "visual": "布料在圆环边缘形成集中放射褶皱，冷硬金属高光与温软肌肤对比鲜明。",
    },
    {
        "id": "SWM-04", "slug": "front-zip-swimsuit",
        "name_zh": "前拉链高开叉泳装", "name_ja": "前ファスナー競泳水着", "name_en": "Front-Zip Competition Swimsuit",
        "aliases": ["拉链竞泳"], "category": "SWM", "subtype": "运动系变体",
        "exposure_level": 2, "rating": 5,
        "tags_cut": ["cut.front_zip", "cut.highleg", "cut.backless"],
        "tags_material": ["mat.pvc", "mat.latex"],
        "tags_accessory": [],
        "tags_state": ["st.unzipped", "st.wet"],
        "danbooru_tags": ["competition_swimsuit", "front_zipper", "highleg", "wet_clothes"],
        "common_palettes": ["藏青+白线", "纯黑+红边", "纯白"],
        "character_archetypes": ["运动系", "高冷", "学姐/成年选手"],
        "summary": "高光泽紧身弹性竞泳面料叠加前中拉链，兼顾专业感与“渐进式开口”张力。",
        "anatomy": "宽肩带、高开叉腿口与沿胸骨延伸的拉链头构成核心视觉。",
        "visual": "强弹性面料呈现湿润镜面高光，拉链微拉处布料向两侧自然翻折张开。",
    },
    # ---------- LIN: 内衣与贴身衣物 ----------
    {
        "id": "LIN-01", "slug": "babydoll",
        "name_zh": "娃娃装透视睡裙", "name_ja": "ベビードール", "name_en": "Babydoll Lingerie",
        "aliases": ["蕾丝睡裙"], "category": "LIN", "subtype": "睡衣情趣化",
        "exposure_level": 3, "rating": 4,
        "tags_cut": ["cut.halterneck", "cut.backless"],
        "tags_material": ["mat.sheer", "mat.lace"],
        "tags_accessory": ["acc.garter"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["babydoll", "see-through", "lace", "lingerie", "nightgown"],
        "common_palettes": ["纯白", "淡粉", "酒红", "魅紫"],
        "character_archetypes": ["温柔", "大小姐", "新婚系"],
        "summary": "胸下高腰收褶、下摆蓬松透明的吊带短睡裙，兼具柔和氛围与若隐若现的透视感。",
        "anatomy": "蕾丝杯面承托上部，下接半透明雪纺或网纱短摆。",
        "visual": "薄纱褶皱重叠处透明度下降形成深色层次，单层处透出肤色轮廓。",
    },
    {
        "id": "LIN-02", "slug": "corset-garter",
        "name_zh": "鱼骨束腰吊袜套装", "name_ja": "コルセット & ガーターベルト", "name_en": "Corset & Garter Set",
        "aliases": ["紧身胸衣套装"], "category": "LIN", "subtype": "塑形内衣",
        "exposure_level": 3, "rating": 5,
        "tags_cut": ["cut.strapless", "cut.backless"],
        "tags_material": ["mat.lace", "mat.satin", "mat.leather"],
        "tags_accessory": ["acc.garter", "acc.thighhighs", "acc.choker"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["corset", "garter_belt", "thighhighs", "lace_trim", "lingerie"],
        "common_palettes": ["黑+红", "象牙白+香槟金", "深紫+黑"],
        "character_archetypes": ["优雅御姐", "大小姐", "哥特风"],
        "summary": "带纵向鱼骨支撑与背部交叉绑带的紧身胸衣，配合吊袜带与长筒袜强化古典仪式感。",
        "anatomy": "纵向骨线收束腰围并托高胸型；下摆垂出 4~6 根吊袜扣带连接袜口。",
        "visual": "袜口与扣夹处的大腿微凹勒肉感，是同人作画中最经典的细节表现点。",
    },
    {
        "id": "LIN-03", "slug": "bodystocking",
        "name_zh": "连体网衣/全包丝袜衣", "name_ja": "ボディストッキング", "name_en": "Bodystocking",
        "aliases": ["全身网袜"], "category": "LIN", "subtype": "连体内衣",
        "exposure_level": 4, "rating": 4,
        "tags_cut": ["cut.crotchless", "cut.keyhole"],
        "tags_material": ["mat.fishnet", "mat.sheer", "mat.lace"],
        "tags_accessory": [],
        "tags_state": ["st.intact", "st.torn"],
        "danbooru_tags": ["bodystocking", "fishnet", "see-through", "crotchless"],
        "common_palettes": ["纯黑", "纯白", "肉色网格"],
        "character_archetypes": ["成熟", "魅惑", "反差系"],
        "summary": "从颈肩延伸至足尖的一体式镂空网格/薄纱衣，兼具包裹感与大面积透肉视觉。",
        "anatomy": "无独立接缝，常在胸前或裆部预留几何开口。",
        "visual": "网格纹理跟随全身三维起伏自然缩放，能够极强地勾勒身体等高线。",
    },
    # ---------- FAN: 幻想与科幻 ----------
    {
        "id": "FAN-01", "slug": "succubus-outfit",
        "name_zh": "经典魅魔装", "name_ja": "サキュバス衣装", "name_en": "Succubus Outfit",
        "aliases": ["恶魔装"], "category": "FAN", "subtype": "魔物娘招牌",
        "exposure_level": 4, "rating": 5,
        "tags_cut": ["cut.highleg", "cut.strapless", "cut.keyhole"],
        "tags_material": ["mat.latex", "mat.pvc", "mat.leather"],
        "tags_accessory": ["acc.choker", "acc.opera_gloves", "acc.thigh_boots"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["succubus", "demon_horns", "demon_wings", "heart_tail", "latex", "thigh_boots"],
        "common_palettes": ["漆黑+深紫", "黑+绯红"],
        "character_archetypes": ["小恶魔", "诱惑系", "强势御姐"],
        "summary": "恶魔角、蝠翼、心形尾搭配漆皮/乳胶紧身衣与长靴，幻想系成人同人的绝对主流。",
        "anatomy": "蝙蝠翼形抹胸边缘、收腰皮质胸衣与过膝尖跟长靴形成凌厉轮廓。",
        "visual": "大面积高反光黑紫材质配鲜红/粉紫边缘反光，轻松营造迷幻夜景氛围。",
    },
    {
        "id": "FAN-02", "slug": "plugsuit",
        "name_zh": "科幻紧身战斗服", "name_ja": "プラグスーツ / ボディスーツ", "name_en": "Sci-Fi Plugsuit / Catsuit",
        "aliases": ["驾驶服", "科幻紧身衣"], "category": "FAN", "subtype": "科幻机能风",
        "exposure_level": 1, "rating": 5,
        "tags_cut": ["cut.front_zip"],
        "tags_material": ["mat.latex", "mat.pvc"],
        "tags_accessory": ["acc.thigh_boots"],
        "tags_state": ["st.intact", "st.unzipped"],
        "danbooru_tags": ["plugsuit", "bodysuit", "shiny_clothes", "skintight", "front_zipper"],
        "common_palettes": ["纯白+青光", "正红+黑", "纯黑+霓虹线"],
        "character_archetypes": ["三无/冷静", "战士", "凛然御姐"],
        "summary": "全包裹零冗余紧身衣，虽露出度低，却通过分区线条与极致光泽强化人体曲线。",
        "anatomy": "肩部装甲饰件、流线型拼色分割与脊椎/前胸拉链结构。",
        "visual": "全包材质的镜面高光条带沿着肌肉走向自然延伸，雕塑感极强。",
    },
    # ---------- BND: 束缚与材质癖好 ----------
    {
        "id": "BND-01", "slug": "body-harness",
        "name_zh": "皮革绑带拘束具", "name_ja": "ボディハーネス", "name_en": "Body Harness",
        "aliases": ["皮带束缚", "绑带内衣"], "category": "BND", "subtype": "亚文化配饰",
        "exposure_level": 5, "rating": 4,
        "tags_cut": ["cut.o_ring"],
        "tags_material": ["mat.leather", "mat.pvc"],
        "tags_accessory": ["acc.harness", "acc.choker", "acc.thigh_boots"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["body_harness", "leather_straps", "o-ring", "choker", "bondage_outfit"],
        "common_palettes": ["哑光黑+银扣", "深红+金扣"],
        "character_archetypes": ["强势/女王", "暗黑风", "反差顺从"],
        "summary": "由纵横交错的窄皮革带与金属环扣构成的几何框架，可外搭于衬衫/内衣或直接穿戴。",
        "anatomy": "胸围横带、肩部斜带、腰胯环带通过金属 O 环/日字扣联动。",
        "visual": "硬质黑带切割柔和曲线，同时带出清晰的勒压凹凸与五金星点反光。",
    },
    {
        "id": "BND-02", "slug": "latex-catsuit",
        "name_zh": "全包乳胶衣", "name_ja": "ラテックススーツ", "name_en": "Latex Catsuit",
        "aliases": ["胶衣", "橡胶紧身衣"], "category": "BND", "subtype": "材质癖好核心",
        "exposure_level": 1, "rating": 5,
        "tags_cut": ["cut.front_zip", "cut.crotchless"],
        "tags_material": ["mat.latex"],
        "tags_accessory": ["acc.opera_gloves", "acc.thigh_boots"],
        "tags_state": ["st.intact", "st.unzipped"],
        "danbooru_tags": ["latex", "catsuit", "shiny_clothes", "skintight", "full_body"],
        "common_palettes": ["镜面纯黑", "漆红", "透明乳胶"],
        "character_archetypes": ["冷艳御姐", "未来感", "特工"],
        "summary": "以镜面级高反光与极度贴合为特征的乳胶连体衣，核心美学聚焦于光影与材质包裹。",
        "anatomy": "一体剪裁几乎无褶皱，仅在关节弯曲处出现锐利紧凑的短折痕。",
        "visual": "大面积连续强高光与纯黑暗部交替，几乎可用金属/玻璃的菲涅尔反射思路刻画。",
    },
    # ---------- TRD: 流行梗与针织变体 ----------
    {
        "id": "TRD-01", "slug": "virgin-killer-sweater",
        "name_zh": "童贞杀手毛衣", "name_ja": "童貞を殺すセーター", "name_en": "Virgin Killer Sweater",
        "aliases": ["露背高领毛衣"], "category": "TRD", "subtype": "网红针织梗",
        "exposure_level": 4, "rating": 5,
        "tags_cut": ["cut.backless", "cut.sideboob", "cut.halterneck"],
        "tags_material": ["mat.ribbed_knit"],
        "tags_accessory": ["acc.thighhighs"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["virgin_killer_sweater", "backless", "sideboob", "ribbed_sweater", "sleeveless_turtleneck"],
        "common_palettes": ["象牙白", "浅灰", "奶杏色"],
        "character_archetypes": ["软萌", "反差萌", "清纯系"],
        "summary": "无袖高领粗针织结构，正面保守温暖而背面与侧乳大面积暴露的经典网络流行款。",
        "anatomy": "高领仅连接前片长条织面，背部依靠腰臀以下环形罗纹固定。",
        "visual": "粗针织罗纹在胸部曲面被拉伸变宽，温暖毛茸质感与大面积裸露反差极强。",
    },
    {
        "id": "TRD-02", "slug": "keyhole-turtleneck",
        "name_zh": "胸前开洞高领毛衣", "name_ja": "穴あきタートルネック", "name_en": "Keyhole Turtleneck Sweater",
        "aliases": ["开胸毛衣", "心形开洞毛衣"], "category": "TRD", "subtype": "网红针织梗",
        "exposure_level": 2, "rating": 5,
        "tags_cut": ["cut.keyhole"],
        "tags_material": ["mat.ribbed_knit"],
        "tags_accessory": ["acc.pantyhose"],
        "tags_state": ["st.intact"],
        "danbooru_tags": ["keyhole_cutout", "turtleneck_sweater", "ribbed_sweater", "cleavage_cutout"],
        "common_palettes": ["纯白", "藏青", "浅粉", "炭黑"],
        "character_archetypes": ["邻家/日常", "温柔系", "丰满"],
        "summary": "常规日常高领紧身毛衣仅在胸前开出钥匙孔、水滴或心形镂空，集中强化聚拢视觉。",
        "anatomy": "高领与长袖完整包裹手臂与脖颈，全衣唯一开口聚焦于胸中。",
        "visual": "纵向针织条纹围绕开口向两侧弧形绕开，强化立体膨出感。",
    },
]

def render_md(e: dict) -> str:
    def fmt_list(lst):
        return "[" + ", ".join(str(x) for x in lst) + "]"

    return f"""---
id: {e['id']}
name_zh: {e['name_zh']}
name_ja: {e['name_ja']}
name_en: {e['name_en']}
aliases: {fmt_list(e['aliases'])}
category: {e['category']}
subtype: {e['subtype']}
exposure_level: {e['exposure_level']}
rating: {e['rating']}
tags_cut: {fmt_list(e['tags_cut'])}
tags_material: {fmt_list(e['tags_material'])}
tags_accessory: {fmt_list(e['tags_accessory'])}
tags_state: {fmt_list(e['tags_state'])}
danbooru_tags: {fmt_list(e['danbooru_tags'])}
common_palettes: {fmt_list(e['common_palettes'])}
character_archetypes: {fmt_list(e['character_archetypes'])}
image_path: ../images/{CAT_DIRS[e['category']]}/{e['id']}.webp
summary: {e['summary']}
---

## 1. 服装解构（Anatomy）
{e['anatomy']}

## 2. 视觉与绘制要点
{e['visual']}
"""

def main():
    force = "--force" in sys.argv
    created = 0
    skipped = 0
    for e in ENTRIES:
        folder = DATA_DIR / CAT_DIRS[e["category"]]
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{e['id']}-{e['slug']}.md"
        if path.exists() and not force:
            skipped += 1
            continue
        path.write_text(render_md(e), encoding="utf-8")
        created += 1
    print(f"DONE: 新建 {created} 个词条，跳过 {skipped} 个已存在词条。")

if __name__ == "__main__":
    main()