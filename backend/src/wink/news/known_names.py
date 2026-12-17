"""Names everyone knows, as Chinese, Japanese and Korean sites write them.

With them a story meets the others that tell it, and Wink can check who it is about.
"""

import re

NAMES = {
    "Amazon": "亞馬遜 亚马逊 アマゾン 아마존",
    "Apple": "蘋果 苹果 アップル 애플",
    "Broadcom": "博通 ブロードコム 브로드컴",
    "ByteDance": "字節跳動 字节跳动 バイトダンス",
    "Google": "谷歌 グーグル 구글",
    "Huawei": "華為 华为 ファーウェイ 화웨이",
    "Hyundai": "현대차 현대자동차 ヒョンデ",
    "Intel": "英特爾 英特尔 インテル 인텔",
    "Kia": "기아",
    "Microsoft": "微軟 微软 マイクロソフト 마이크로소프트",
    "Micron": "美光 マイクロン 마이크론",
    "Musk": "馬斯克 马斯克 マスク氏 머스크",
    "Nintendo": "任天堂 닌텐도",
    "Nvidia": "輝達 英偉達 英伟达 エヌビディア 엔비디아",
    "Qualcomm": "高通 クアルコム 퀄컴",
    "Samsung": "三星 サムスン 삼성",
    "Shinkansen": "新幹線",
    "SoftBank": "軟銀 软银 ソフトバンク 소프트뱅크",
    "Sony": "索尼 ソニー 소니",
    "Tencent": "騰訊 腾讯 テンセント 텐센트",
    "Tesla": "特斯拉 テスラ 테슬라",
    "Texas": "德州 得州 テキサス 텍사스",
    "Toyota": "豐田 丰田 トヨタ 도요타",
    "Trump": "川普 特朗普 トランプ 트럼프",
    "TSMC": "台積電 台积电",
    "Virginia": "維吉尼亞 弗吉尼亚 バージニア 버지니아",
    "Xiaomi": "小米 シャオミ 샤오미",
}
ENGLISH = {local: name for name, forms in NAMES.items() for local in forms.split()}
LOCAL = re.compile("|".join(sorted(ENGLISH, key=len, reverse=True)))


def in_english(text: str) -> str:
    """The same text, with these names as English writes them."""
    return LOCAL.sub(lambda name: f" {ENGLISH[name[0]]} ", text)
