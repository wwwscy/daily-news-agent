"""Mock news data for testing and demo"""

from ..models.schemas import NewsItemResponse


MOCK_NEWS: list[NewsItemResponse] = [
    NewsItemResponse(
        title="习近平主持召开中央全面深化改革委员会第五次会议",
        source="新华网",
        url="https://www.news.cn/politics/",
        published_at="2026-04-18 09:00",
        content="国家主席习近平4月18日在北京主持召开中央全面深化改革委员会第五次会议，强调要坚持...",
        category="时政",
    ),
    NewsItemResponse(
        title="国务院常务会议：部署进一步做好稳就业工作",
        source="中国政府网",
        url="https://www.gov.cn/",
        published_at="2026-04-18 10:30",
        content="国务院总理李强4月17日主持召开国务院常务会议，审议通过《关于进一步做好稳就业工作的意见》...",
        category="政策",
    ),
    NewsItemResponse(
        title="外交部发言人就中美经贸关系答记者问",
        source="外交部",
        url="https://www.mfa.gov.cn/",
        published_at="2026-04-18 11:00",
        content="外交部发言人在例行记者会上表示，中美经贸关系的本质是互利共赢...",
        category="国际",
    ),
    NewsItemResponse(
        title="国家统计局发布一季度经济数据：GDP同比增长5.3%",
        source="国家统计局",
        url="https://www.stats.gov.cn/",
        published_at="2026-04-17 15:00",
        content="一季度国内生产总值296299亿元，按不变价格计算，同比增长5.3%...",
        category="经济",
    ),
    NewsItemResponse(
        title="科技部等七部门联合印发《关于加快推动未来产业创新的意见》",
        source="科技部",
        url="https://www.most.gov.cn/",
        published_at="2026-04-17 14:00",
        content="意见提出要加快布局量子计算、类脑智能、人形机器人等未来产业...",
        category="科技",
    ),
    NewsItemResponse(
        title="博鳌亚洲论坛2026年年会在海南举行",
        source="央视新闻",
        url="https://www.cctv.com/",
        published_at="2026-04-16 09:00",
        content="博鳌亚洲论坛2026年年会在海南博鳌举行，主题为'在世界中寻找机遇'...",
        category="综合",
    ),
    NewsItemResponse(
        title="中办国办印发《关于加强新时代高技能人才队伍建设的意见》",
        source="新华网",
        url="https://www.news.cn/",
        published_at="2026-04-16 11:00",
        content='意见提出到"十四五"期末，高技能人才占技能人才比例达到35%...',
        category="政策",
    ),
    NewsItemResponse(
        title="中国一季度外贸进出口总值突破10万亿元",
        source="商务部",
        url="https://www.mofcom.gov.cn/",
        published_at="2026-04-15 10:00",
        content="一季度货物贸易进出口总值10.3万亿元，同比增长4.8%...",
        category="经济",
    ),
    NewsItemResponse(
        title="神舟二十号载人飞船发射取得圆满成功",
        source="新华网",
        url="https://www.news.cn/",
        published_at="2026-04-15 08:00",
        content="4月15日，神舟二十号载人飞船在酒泉卫星发射中心成功发射...",
        category="时政",
    ),
    NewsItemResponse(
        title="二十届中央第三轮巡视完成进驻将对26家中管企业开展常规巡视",
        source="中央纪委国家监委",
        url="https://www.ccdi.gov.cn/",
        published_at="2026-04-14 16:00",
        content="经党中央批准，二十届中央第三轮巡视将对26家国有重要骨干企业开展常规巡视...",
        category="时政",
    ),
]


def get_mock_news() -> list[NewsItemResponse]:
    """Return mock news data for demo/testing."""
    return MOCK_NEWS
