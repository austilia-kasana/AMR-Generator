"""Build the repeatable AMR max-tier decision from the current playset."""


def max_tier_decision(project_ids):
    """Use the current owner and location, including projects moved in a save."""
    lines = [
        'country_decisions = {',
        '\tAMR_max_all_monuments = {',
        '\t\tmajor = yes',
        '\t\tpotential = {',
        '\t\t\tai = no                     # the AI never takes this',
        '\t\t}',
        '\t\tai_will_do = { factor = 0 }',
        '\t\tallow = { }',
        '\t\teffect = {',
        '\t\t\tlog = "AMR: all owned monuments set to tier 3"',
    ]
    # EU4 的效果提示可能在循环内层 if.limit 中丢失省份作用域。
    # 每条分支直接筛选自有省份。tier 是下界，必须同时排除下一等级。
    for key in sorted(set(project_ids)):
        for tier in range(3):
            lines.append(
                'every_owned_province = { limit = { '
                f'has_great_project = {{ type = {key} tier = {tier} }} '
                f'NOT = {{ has_great_project = {{ type = {key} tier = {tier + 1} }} }} }} '
                f'add_great_project_tier = {{ type = {key} tier = {3 - tier} }} }}'
            )
    lines.extend(['}', '}', '}'])
    return '\n'.join(lines) + '\n'
