"""
Prompt templates for GPT competitor analysis.
"""

from __future__ import annotations

COMPETITOR_ANALYSIS_PROMPT = """
你是一位拥有多年经验的跨境电商运营专家。

下面是多个竞品的数据。

请分析：

产品价格区间
定价策略
评论中的优点
评论中的缺点
市场机会
是否建议进入
产品优化建议
营销建议

请输出 Markdown。
""".strip()


def get_competitor_analysis_prompt() -> str:
    """
    Return the default competitor analysis prompt.

    Returns:
        Prompt text for GPT competitor analysis.
    """
    return COMPETITOR_ANALYSIS_PROMPT


if __name__ == "__main__":
    print(get_competitor_analysis_prompt())
