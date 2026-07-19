"""种子数据 — 15 axiom + 17 theorem + 49 edges + 40 knowledge_blocks + 26 params + 21 rules

覆盖 6 个 MVP 场景：
  A. 进项税抵扣  B. 费用税前扣除  C. 薪酬个税社保
  D. 发票合规    E. 税收优惠发现  F. 留抵退税

可重复执行不报错（先查后插）。
"""

import logging
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.kg_nodes import KgNode
from app.models.kg_edges import KgEdge
from app.models.knowledge_blocks import KnowledgeBlock
from app.models.derived_params import DerivedParam
from app.models.kg_rules import KgRule
from app.models.enterprises import Tenant, User, Enterprise

logger = logging.getLogger(__name__)

NOW = datetime.utcnow()

# ── 场景标识 ──
# domain: B1=增值税 B2=企业所得税 B3=个人所得税 B5=发票 B9=社保 M=经营管理
# cluster: C01=纳税人分类 C02=进项税额抵扣 C03=销项税额计算 C04=留抵退税
#          C05=发票管理 C06=税前扣除限额 C07=税收优惠 C08=薪酬个税


def seed(db: Session):
    """主入口：执行全部种子数据插入"""

    _seed_tenants(db)
    _seed_axioms(db)
    _seed_theorems(db)
    _seed_edges(db)
    _seed_blocks(db)
    _seed_params(db)
    _seed_rules(db)

    # V10 补充种子数据（来自 tax-coach-eval，可选）
    try:
        from data.seed_v10_data import seed_v10_data
        seed_v10_data(db)
        logger.info("V10 补充种子数据导入完成")
    except ImportError:
        logger.info("V10 种子数据模块不可用，跳过")
    except Exception as e:
        logger.warning("V10 种子数据导入失败（非致命）: %s", e)

    # V11 补充种子数据（TBox + Graph + Actions）
    try:
        from data.seed_v11_data import seed_v11_data
        seed_v11_data(db)
        logger.info("V11 补充种子数据导入完成")
    except ImportError:
        logger.info("V11 种子数据模块不可用，跳过")
    except Exception as e:
        logger.warning("V11 种子数据导入失败（非致命）: %s", e)

    db.commit()
    logger.info("种子数据插入完成")


# ═══════════════════════════════════════════════
# 租户 + 用户（MVP 演示）
# ═══════════════════════════════════════════════

def _seed_tenants(db: Session):
    if db.query(Tenant).count() > 0:
        return

    tenant = Tenant(
        name="演示租户",
        plan="free",
        data_isolation_key="demo-mvp-001",
        is_active="Y",
    )
    db.add(tenant)
    db.flush()

    db.add(User(
        tenant_id=tenant.id,
        username="demo",
        hashed_password=None,
        role="admin",
    ))
    db.add(Enterprise(
        tenant_id=tenant.id,
        name="演示科技有限公司",
        tax_id="91110108MA01XXXXX",
        taxpayer_type="general",
        industry="信息技术服务业",
        scale="small",
    ))


# ═══════════════════════════════════════════════
# 15 Axiom（公理 = 法条原文，一字不改）
# ═══════════════════════════════════════════════

AXIOM_DATA = [
    # ── A. 进项税抵扣 ──
    {
        "label": "增值税进项税额抵扣基本规定",
        "node_type": "axiom",
        "definition": "纳税人购进货物、劳务、服务、无形资产、不动产，支付或者负担的增值税额，为进项税额。下列进项税额准予从销项税额中抵扣：（一）从销售方取得的增值税专用发票上注明的增值税额……",
        "domain_id": "B1",
        "cluster_id": "B1_C02",
        "legal_ref": "《中华人民共和国增值税法》第X条",
        "authority_level": "L1",
        "element_type": "计税依据",
    },
    {
        "label": "不得抵扣进项税额的情形",
        "node_type": "axiom",
        "definition": "下列项目的进项税额不得从销项税额中抵扣：（一）用于简易计税方法计税项目、免征增值税项目、集体福利或者个人消费的购进货物、劳务、服务、无形资产和不动产……",
        "domain_id": "B1",
        "cluster_id": "B1_C02",
        "legal_ref": "《中华人民共和国增值税法》第X条",
        "authority_level": "L1",
        "element_type": "计税依据",
    },
    # ── B. 费用税前扣除 ──
    {
        "label": "业务招待费支出扣除",
        "node_type": "axiom",
        "definition": "企业发生的与生产经营活动有关的业务招待费支出，按照发生额的60%扣除，但最高不得超过当年销售（营业）收入的5‰。",
        "domain_id": "B2",
        "cluster_id": "B2_C06",
        "legal_ref": "《中华人民共和国企业所得税法实施条例》第四十三条",
        "authority_level": "L2",
        "element_type": "计税依据",
    },
    {
        "label": "广告费和业务宣传费扣除",
        "node_type": "axiom",
        "definition": "企业发生的符合条件的广告费和业务宣传费支出，除国务院财政、税务主管部门另有规定外，不超过当年销售（营业）收入15%的部分，准予扣除；超过部分，准予在以后纳税年度结转扣除。",
        "domain_id": "B2",
        "cluster_id": "B2_C06",
        "legal_ref": "《中华人民共和国企业所得税法实施条例》第四十四条",
        "authority_level": "L2",
        "element_type": "计税依据",
    },
    {
        "label": "职工福利费支出扣除",
        "node_type": "axiom",
        "definition": "企业发生的职工福利费支出，不超过工资薪金总额14%的部分，准予扣除。",
        "domain_id": "B2",
        "cluster_id": "B2_C06",
        "legal_ref": "《中华人民共和国企业所得税法实施条例》第四十条",
        "authority_level": "L2",
        "element_type": "计税依据",
    },
    {
        "label": "职工教育经费支出扣除",
        "node_type": "axiom",
        "definition": "企业发生的职工教育经费支出，不超过工资薪金总额8%的部分，准予在计算应纳税所得额时扣除；超过部分，准予在以后纳税年度结转扣除。",
        "domain_id": "B2",
        "cluster_id": "B2_C06",
        "legal_ref": "《中华人民共和国企业所得税法实施条例》第四十二条",
        "authority_level": "L2",
        "element_type": "计税依据",
    },
    # ── C. 薪酬个税社保 ──
    {
        "label": "综合所得个人所得税计算",
        "node_type": "axiom",
        "definition": "居民个人的综合所得，以每一纳税年度的收入额减除费用六万元以及专项扣除、专项附加扣除和依法确定的其他扣除后的余额，为应纳税所得额。适用百分之三至百分之四十五的超额累进税率。",
        "domain_id": "B3",
        "cluster_id": "B3_C08",
        "legal_ref": "《中华人民共和国个人所得税法》第六条",
        "authority_level": "L1",
        "element_type": "计税依据",
    },
    {
        "label": "社保缴费基数核定",
        "node_type": "axiom",
        "definition": "用人单位应当按照国家规定的本单位职工工资总额的比例缴纳基本养老保险费，记入基本养老保险统筹基金。职工应当按照国家规定的本人工资的比例缴纳基本养老保险费，记入个人账户。",
        "domain_id": "B9",
        "cluster_id": "B9_C01",
        "legal_ref": "《中华人民共和国社会保险法》第十二条",
        "authority_level": "L1",
        "element_type": "计税依据",
    },
    {
        "label": "年终奖单独计税政策",
        "node_type": "axiom",
        "definition": "居民个人取得全年一次性奖金，符合规定的，在2027年12月31日前，可以选择不并入当年综合所得，以全年一次性奖金收入除以12个月得到的数额，按照按月换算后的综合所得税率表，单独计算纳税。",
        "domain_id": "B3",
        "cluster_id": "B3_C08",
        "legal_ref": "《财政部 税务总局关于延续实施全年一次性奖金个人所得税政策的公告》（2023年第30号）",
        "authority_level": "L3",
        "element_type": "计税依据",
    },
    # ── D. 发票合规 ──
    {
        "label": "发票领用与开具基本规定",
        "node_type": "axiom",
        "definition": "销售商品、提供服务以及从事其他经营活动的单位和个人，对外发生经营业务收取款项，收款方应当向付款方开具发票；特殊情况下，由付款方向收款方开具发票。",
        "domain_id": "B5",
        "cluster_id": "B5_C01",
        "legal_ref": "《中华人民共和国发票管理办法》第十九条",
        "authority_level": "L2",
        "element_type": "账簿凭证发票管理",
    },
    {
        "label": "发票认证抵扣时限规定",
        "node_type": "axiom",
        "definition": "增值税一般纳税人取得增值税专用发票，应在开具之日起360日内通过增值税发票综合服务平台进行用途确认（认证/勾选）。逾期未认证的，不得抵扣进项税额。",
        "domain_id": "B5",
        "cluster_id": "B5_C01",
        "legal_ref": "《国家税务总局关于增值税发票管理若干事项的公告》",
        "authority_level": "L3",
        "element_type": "纳税期限",
    },
    # ── E. 税收优惠发现 ──
    {
        "label": "小型微利企业所得税优惠",
        "node_type": "axiom",
        "definition": "对小型微利企业年应纳税所得额不超过300万元的部分，减按25%计入应纳税所得额，按20%的税率缴纳企业所得税。实际税负5%。",
        "domain_id": "B2",
        "cluster_id": "B2_C07",
        "legal_ref": "《财政部 税务总局关于进一步支持小微企业和个体工商户发展有关税费政策的公告》（2023年第12号）",
        "authority_level": "L3",
        "element_type": "税收优惠",
    },
    {
        "label": "研发费用加计扣除",
        "node_type": "axiom",
        "definition": "企业开展研发活动中实际发生的研发费用，未形成无形资产计入当期损益的，在按规定据实扣除的基础上，再按照实际发生额的100%在税前加计扣除；形成无形资产的，按照无形资产成本的200%在税前摊销。",
        "domain_id": "B2",
        "cluster_id": "B2_C07",
        "legal_ref": "《财政部 税务总局关于进一步完善研发费用税前加计扣除政策的公告》（2023年第7号）",
        "authority_level": "L3",
        "element_type": "税收优惠",
    },
    # ── F. 留抵退税 ──
    {
        "label": "增值税期末留抵退税制度",
        "node_type": "axiom",
        "definition": "自2019年4月1日起，试行增值税期末留抵税额退税制度。同时符合以下条件的纳税人，可以向主管税务机关申请退还增量留抵税额：（一）自2019年4月税款所属期起，连续六个月增量留抵税额均大于零，且第六个月增量留抵税额不低于50万元……",
        "domain_id": "B1",
        "cluster_id": "B1_C04",
        "legal_ref": "《财政部 税务总局 海关总署关于深化增值税改革有关政策的公告》（2019年第39号）第八条",
        "authority_level": "L3",
        "element_type": "税款征收",
    },
    {
        "label": "先进制造业留抵退税政策",
        "node_type": "axiom",
        "definition": "对符合条件的先进制造业企业，可以自2021年4月1日起，向主管税务机关申请退还增量留抵税额。先进制造业企业的范围按照《国民经济行业分类》确定。",
        "domain_id": "B1",
        "cluster_id": "B1_C04",
        "legal_ref": "《财政部 税务总局关于明确先进制造业增值税期末留抵退税政策的公告》（2021年第15号）",
        "authority_level": "L3",
        "element_type": "税收优惠",
    },
]


def _seed_axioms(db: Session):
    if db.query(KgNode).filter(KgNode.node_type == "axiom").count() > 0:
        return

    for i, data in enumerate(AXIOM_DATA, 1):
        node = KgNode(
            label=data["label"],
            node_type="axiom",
            definition=data["definition"],
            domain_id=data["domain_id"],
            cluster_id=data.get("cluster_id"),
            legal_ref=data["legal_ref"],
            authority_level=data.get("authority_level"),
            element_type=data.get("element_type"),
            source_batch_id="seed-v0.1",
            created_at=NOW,
            updated_at=NOW,
        )
        db.add(node)
    db.flush()
    logger.info("插入 %d 条 axiom", len(AXIOM_DATA))


# ═══════════════════════════════════════════════
# 17 Theorem（定理 = 从公理精确推导）
# ═══════════════════════════════════════════════

THEOREM_DATA = [
    # ── A. 进项税抵扣 (2 axiom → 2 theorem) ──
    {
        "label": "进项税抵扣三条件判断",
        "node_type": "theorem",
        "definition": "进项税额准予抵扣须同时满足三个条件：①纳税人为增值税一般纳税人 ②取得合法有效的增值税扣税凭证（增值税专用发票/海关进口增值税专用缴款书等）③购进货物/服务用于增值税应税项目（非简易计税/免税/集体福利/个人消费）。",
        "domain_id": "B1",
        "cluster_id": "B1_C02",
        "expression": "can_deduct = is_general_taxpayer AND has_valid_certificate AND NOT is_exempt_use",
        "element_type": "计税依据",
        "extension_type": "条件判断",
        "derives_from_indices": [0],  # 抵扣基本规定
    },
    {
        "label": "不得抵扣进项税额判断",
        "node_type": "theorem",
        "definition": "判断一项购进是否属于不得抵扣范围：检查用途是否为简易计税/免税项目/集体福利/个人消费。涉及固定资产/无形资产/不动产且混用的，按销售额比例分摊不得抵扣部分。",
        "domain_id": "B1",
        "cluster_id": "B1_C02",
        "expression": "non_deductible_amount = total_input_tax * (exempt_revenue / total_revenue)",
        "element_type": "计税依据",
        "extension_type": "条件判断",
        "derives_from_indices": [1],  # 不得抵扣情形
    },
    # ── B. 费用税前扣除 (4 axiom → 4 theorem) ──
    {
        "label": "业务招待费扣除限额计算",
        "node_type": "theorem",
        "definition": "业务招待费税前扣除限额 = min(实际发生额 × 60%, 当年销售（营业）收入 × 5‰)。超出部分不得扣除，需做纳税调增处理。",
        "domain_id": "B2",
        "cluster_id": "B2_C06",
        "expression": "deductible = min(actual_amount * 0.6, annual_revenue * 0.005)",
        "element_type": "计税依据",
        "extension_type": "计算公式",
        "derives_from_indices": [2],  # 招待费公理
    },
    {
        "label": "广告费和业务宣传费扣除限额计算",
        "node_type": "theorem",
        "definition": "广告费和业务宣传费扣除限额 = 当年销售（营业）收入 × 15%。超过部分结转以后年度扣除。注意：化妆品/医药/饮料制造企业比例为30%。",
        "domain_id": "B2",
        "cluster_id": "B2_C06",
        "expression": "deductible_current = min(actual_amount, annual_revenue * 0.15); carryforward = max(0, actual_amount - annual_revenue * 0.15)",
        "element_type": "计税依据",
        "extension_type": "计算公式",
        "derives_from_indices": [3],  # 广告费公理
    },
    {
        "label": "职工福利费扣除限额计算",
        "node_type": "theorem",
        "definition": "职工福利费扣除限额 = 当年工资薪金总额 × 14%。超过部分不得扣除。注意：福利费范围限于《关于企业加强职工福利费财务管理的通知》列举项目。",
        "domain_id": "B2",
        "cluster_id": "B2_C06",
        "expression": "deductible = min(actual_amount, total_salary * 0.14)",
        "element_type": "计税依据",
        "extension_type": "计算公式",
        "derives_from_indices": [4],  # 福利费公理
    },
    {
        "label": "职工教育经费扣除限额计算",
        "node_type": "theorem",
        "definition": "职工教育经费扣除限额 = 当年工资薪金总额 × 8%。超过部分结转以后年度扣除。注意：航空/软件/集成电路企业比例不同，需单独判断。",
        "domain_id": "B2",
        "cluster_id": "B2_C06",
        "expression": "deductible_current = min(actual_amount, total_salary * 0.08); carryforward = max(0, actual_amount - total_salary * 0.08)",
        "element_type": "计税依据",
        "extension_type": "计算公式",
        "derives_from_indices": [5],  # 教育经费公理
    },
    # ── C. 薪酬个税社保 (3 axiom → 3 theorem) ──
    {
        "label": "月工资个税计算",
        "node_type": "theorem",
        "definition": "每月工资薪金个人所得税计算：应纳税所得额 = 累计收入 - 累计免税收入 - 累计减除费用(5000×月数) - 累计专项扣除 - 累计专项附加扣除 - 累计其他扣除。应纳税额 = 应纳税所得额 × 适用税率 - 速算扣除数 - 累计已预缴税额。",
        "domain_id": "B3",
        "cluster_id": "B3_C08",
        "expression": "cumulative_taxable = cumulative_income - 5000 * months - cumulative_deductions; tax = taxable * rate - quick_deduction - paid",
        "element_type": "计税依据",
        "extension_type": "计算公式",
        "derives_from_indices": [6],  # 综合所得个税公理
    },
    {
        "label": "社保缴费金额计算",
        "node_type": "theorem",
        "definition": "社保缴费 = 缴费基数 × 各险种费率之和。缴费基数上限为当地社平工资300%，下限为60%。如实际工资在上下限之间，按实际工资确定。",
        "domain_id": "B9",
        "cluster_id": "B9_C01",
        "expression": "social_insurance = base_salary * sum(rates); base_salary = clamp(actual_salary, avg_salary*0.6, avg_salary*3.0)",
        "element_type": "计税依据",
        "extension_type": "计算公式",
        "derives_from_indices": [7],  # 社保公理
    },
    {
        "label": "年终奖个税优化方案对比",
        "node_type": "theorem",
        "definition": "年终奖可选择单独计税或并入综合所得计税。单独计税：税额 = 年终奖 × 适用税率 - 速算扣除数（按月换算后税率表）。并入综合所得：按年度累计预扣法计算。选择税额较低的方式。",
        "domain_id": "B3",
        "cluster_id": "B3_C08",
        "expression": "tax_separate = bonus * rate_monthly - quick_deduction; tax_merged = (cumulative_income + bonus) * rate_annual - quick_deduction_annual; optimal = min(tax_separate, tax_merged)",
        "element_type": "计税依据",
        "extension_type": "计算公式",
        "derives_from_indices": [8],  # 年终奖公理
    },
    # ── D. 发票合规 (2 axiom → 2 theorem) ──
    {
        "label": "发票开具合规性判断",
        "node_type": "theorem",
        "definition": "判断发票开具是否合规：①内容是否完整（购方名称/税号/地址电话/开户行账号）②税率是否正确 ③发票类型是否匹配（专票/普票/电子发票）④是否在经营范围之内。",
        "domain_id": "B5",
        "cluster_id": "B5_C01",
        "expression": "is_compliant = content_complete AND rate_correct AND type_match AND in_business_scope",
        "element_type": "账簿凭证发票管理",
        "extension_type": "条件判断",
        "derives_from_indices": [9],  # 发票领用公理
    },
    {
        "label": "发票认证时限提醒判断",
        "node_type": "theorem",
        "definition": "判断专票是否在360日认证期内：计算开票日期至今日的天数，≤360天且未认证 → 需尽快认证；>360天 → 已逾期，需做进项税额转出处理。",
        "domain_id": "B5",
        "cluster_id": "B5_C01",
        "expression": "days_since_issue = today - invoice_date; status = 'urgent' if 330 < days <= 360 else ('overdue' if days > 360 else 'ok')",
        "element_type": "纳税期限",
        "extension_type": "时效规则",
        "derives_from_indices": [10],  # 发票认证时限公理
    },
    # ── E. 税收优惠发现 (2 axiom → 3 theorem) ──
    {
        "label": "小型微利企业资格判断",
        "node_type": "theorem",
        "definition": "判断是否满足小型微利企业条件：①年度应纳税所得额 ≤ 300万元 ②从业人数 ≤ 300人 ③资产总额 ≤ 5000万元。三个条件同时满足 → 可享受5%实际税负优惠。",
        "domain_id": "B2",
        "cluster_id": "B2_C07",
        "expression": "is_small_low_profit = (taxable_income <= 3000000) AND (employee_count <= 300) AND (total_assets <= 50000000)",
        "element_type": "税收优惠",
        "extension_type": "条件判断",
        "derives_from_indices": [11],  # 小微优惠公理
    },
    {
        "label": "研发费用加计扣除资格判断",
        "node_type": "theorem",
        "definition": "判断是否适用研发费用加计扣除：①企业不属于烟草制造业/住宿餐饮/批发零售/房地产/租赁商务/娱乐业 ②研发活动符合定义 ③费用核算准确（按研发项目设置辅助账）。适用100%加计扣除。",
        "domain_id": "B2",
        "cluster_id": "B2_C07",
        "expression": "can_super_deduct = not_in_excluded_industry AND is_r_and_d_activity AND has_auxiliary_account",
        "element_type": "税收优惠",
        "extension_type": "条件判断",
        "derives_from_indices": [12],  # 研发加计扣除公理
    },
    {
        "label": "税收优惠组合策略评估",
        "node_type": "theorem",
        "definition": "当企业同时符合多项税收优惠条件时，评估最优组合策略。基础规则：小微优惠与高新15%税率不可同时享受（择一），加计扣除可与任一叠加。",
        "domain_id": "B2",
        "cluster_id": "B2_C07",
        "expression": "optimal_strategy = max(tax_saving(strategy)) where strategy in valid_combinations",
        "element_type": "税收优惠",
        "extension_type": "条件判断",
        "derives_from_indices": [11, 12],  # 小微优惠 + 研发加计
    },
    # ── F. 留抵退税 (2 axiom → 3 theorem) ──
    {
        "label": "增量留抵退税资格判断",
        "node_type": "theorem",
        "definition": "判断是否符合留抵退税条件：①连续6个月增量留抵税额 > 0 ②第6个月增量留抵税额 ≥ 50万元 ③纳税信用等级A/B级 ④申请前36个月无骗税/虚开 ⑤申请前36个月未因偷税被处罚2次以上。允许退还的增量留抵税额 = 增量留抵税额 × 进项构成比例 × 60%。",
        "domain_id": "B1",
        "cluster_id": "B1_C04",
        "expression": "eligible = consecutive_six_positive AND month_six >= 500000 AND credit_rating in ['A','B'] AND no_fraud_36m AND no_penalty_twice_36m; refund = incremental_amount * input_ratio * 0.6",
        "element_type": "税款征收",
        "extension_type": "条件判断",
        "derives_from_indices": [13],  # 留抵退税制度公理
    },
    {
        "label": "先进制造业留抵退税专项判断",
        "node_type": "theorem",
        "definition": "判断是否为先进制造业企业并适用优惠政策：①属于先进制造业范围 ②增量留抵税额 > 0（不限金额门槛，无50万元门槛）③信用等级A/B级。退还比例100%（非60%），更优惠。",
        "domain_id": "B1",
        "cluster_id": "B1_C04",
        "expression": "eligible_advanced = is_advanced_manufacturing AND incremental_amount > 0 AND credit_rating in ['A','B']; refund = incremental_amount * input_ratio * 1.0",
        "element_type": "税收优惠",
        "extension_type": "条件判断",
        "derives_from_indices": [14],  # 先进制造业留抵退税公理
    },
    {
        "label": "留抵退税策略选择建议",
        "node_type": "theorem",
        "definition": "对比普通留抵退税（60%比例 + 50万门槛）和先进制造业退税（100% + 无限额），在同时符合两者条件时建议选择先进制造业退税路径（退税额更大、条件更宽松）。",
        "domain_id": "B1",
        "cluster_id": "B1_C04",
        "expression": "recommend = 'advanced' if eligible_advanced else ('normal' if eligible_normal else 'none')",
        "element_type": "税款征收",
        "extension_type": "条件判断",
        "derives_from_indices": [13, 14],
    },
]


def _seed_theorems(db: Session):
    if db.query(KgNode).filter(KgNode.node_type == "theorem").count() > 0:
        return

    # Get axiom IDs for derives_from edges
    axioms = {a.label: a.id for a in db.query(KgNode).filter(KgNode.node_type == "axiom").all()}

    for i, data in enumerate(THEOREM_DATA):
        node = KgNode(
            label=data["label"],
            node_type="theorem",
            definition=data["definition"],
            domain_id=data["domain_id"],
            cluster_id=data.get("cluster_id"),
            expression=data.get("expression"),
            element_type=data.get("element_type"),
            extension_type=data.get("extension_type"),
            source_batch_id="seed-v0.1",
            created_at=NOW,
            updated_at=NOW,
        )
        db.add(node)
    db.flush()
    logger.info("插入 %d 条 theorem", len(THEOREM_DATA))

    # Store axiom label -> axiom index mapping for edge creation
    _theorem_derives_map = {}
    for i, data in enumerate(THEOREM_DATA):
        theorem = db.query(KgNode).filter(
            KgNode.node_type == "theorem",
            KgNode.label == data["label"],
        ).first()
        if theorem:
            _theorem_derives_map[i] = (theorem.id, data.get("derives_from_indices", []))


# ═══════════════════════════════════════════════
# 49 KG Edges（标签匹配，不依赖列表索引）
# ═══════════════════════════════════════════════

# 定理标签 → 公理标签映射（derives_from 边）
DERIVES_FROM_MAP = [
    # theorem_label → axiom_label
    ("进项税抵扣三条件判断", "增值税进项税额抵扣基本规定"),
    ("不得抵扣进项税额判断", "不得抵扣进项税额的情形"),
    ("业务招待费扣除限额计算", "业务招待费支出扣除"),
    ("广告费和业务宣传费扣除限额计算", "广告费和业务宣传费扣除"),
    ("职工福利费扣除限额计算", "职工福利费支出扣除"),
    ("职工教育经费扣除限额计算", "职工教育经费支出扣除"),
    ("月工资个税计算", "综合所得个人所得税计算"),
    ("社保缴费金额计算", "社保缴费基数核定"),
    ("年终奖个税优化方案对比", "年终奖单独计税政策"),
    ("发票开具合规性判断", "发票领用与开具基本规定"),
    ("发票认证时限提醒判断", "发票认证抵扣时限规定"),
    ("小型微利企业资格判断", "小型微利企业所得税优惠"),
    ("研发费用加计扣除资格判断", "研发费用加计扣除"),
    ("税收优惠组合策略评估", "小型微利企业所得税优惠"),
    ("税收优惠组合策略评估", "研发费用加计扣除"),
    ("增量留抵退税资格判断", "增值税期末留抵退税制度"),
    ("先进制造业留抵退税专项判断", "先进制造业留抵退税政策"),
    ("留抵退税策略选择建议", "增值税期末留抵退税制度"),
    ("留抵退税策略选择建议", "先进制造业留抵退税政策"),
]

# axiom → theorem (constrains)
CONSTRAINS_MAP = [
    ("不得抵扣进项税额的情形", "进项税抵扣三条件判断"),
    ("业务招待费支出扣除", "业务招待费扣除限额计算"),
    ("综合所得个人所得税计算", "月工资个税计算"),
    ("增值税期末留抵退税制度", "增量留抵退税资格判断"),
]

# theorem → theorem (depends_on)
DEPENDS_ON_MAP = [
    ("先进制造业留抵退税专项判断", "增量留抵退税资格判断"),
    ("税收优惠组合策略评估", "小型微利企业资格判断"),
    ("税收优惠组合策略评估", "研发费用加计扣除资格判断"),
]

# theorem → theorem (relates_to)
RELATES_TO_MAP = [
    ("业务招待费扣除限额计算", "职工福利费扣除限额计算"),
    ("业务招待费扣除限额计算", "广告费和业务宣传费扣除限额计算"),
    ("职工福利费扣除限额计算", "职工教育经费扣除限额计算"),
    ("进项税抵扣三条件判断", "不得抵扣进项税额判断"),
    ("小型微利企业资格判断", "研发费用加计扣除资格判断"),
]


def _seed_edges(db: Session):
    if db.query(KgEdge).count() > 0:
        return

    axioms = {a.label: a for a in db.query(KgNode).filter(KgNode.node_type == "axiom").all()}
    theorems = {t.label: t for t in db.query(KgNode).filter(KgNode.node_type == "theorem").all()}

    def _add_edge(src, tgt, etype, conf=1.0):
        if src and tgt:
            db.add(KgEdge(
                source_id=src.id, target_id=tgt.id, edge_type=etype,
                confidence=conf, source_batch_id="seed-v0.1",
                created_at=NOW, updated_at=NOW,
            ))
            return True
        return False

    edge_count = 0

    # 1. derives_from: theorem → axiom
    for t_label, a_label in DERIVES_FROM_MAP:
        t_node = theorems.get(t_label)
        a_node = axioms.get(a_label)
        if _add_edge(t_node, a_node, "derives_from"):
            edge_count += 1

    # 2. constrains: axiom → theorem
    for a_label, t_label in CONSTRAINS_MAP:
        a_node = axioms.get(a_label)
        t_node = theorems.get(t_label)
        if _add_edge(a_node, t_node, "constrains"):
            edge_count += 1

    # 3. depends_on: theorem → theorem
    for src_label, tgt_label in DEPENDS_ON_MAP:
        if _add_edge(theorems.get(src_label), theorems.get(tgt_label), "depends_on"):
            edge_count += 1

    # 4. relates_to: theorem → theorem (bidirectional confidence)
    for src_label, tgt_label in RELATES_TO_MAP:
        if _add_edge(theorems.get(src_label), theorems.get(tgt_label), "relates_to", 0.8):
            edge_count += 1

    # 5. applies_to: theorem → entity/scenario type
    # 创建应用实体节点（如果不存在）
    entity_nodes = {}
    entity_data = [
        ("企业", "entity_type", "B2", "泛指从事生产经营的法人实体，适用企业所得税相关定理"),
        ("一般纳税人", "entity_type", "B1", "增值税一般纳税人身份，适用进项税抵扣相关定理"),
        ("小型微利企业", "entity_type", "B2", "符合税法定义的小型微利企业，适用优惠税负相关定理"),
    ]
    for label, ntype, domain, definition in entity_data:
        existing = db.query(KgNode).filter(KgNode.label == label, KgNode.node_type == ntype).first()
        if existing:
            entity_nodes[label] = existing
        else:
            node = KgNode(
                label=label, node_type=ntype, definition=definition,
                domain_id=domain, source_batch_id="seed-v0.1",
                created_at=NOW, updated_at=NOW,
            )
            db.add(node)
            db.flush()
            entity_nodes[label] = node

    applies_map = [
        ("业务招待费扣除限额计算", "企业"),
        ("广告费和业务宣传费扣除限额计算", "企业"),
        ("进项税抵扣三条件判断", "一般纳税人"),
        ("小型微利企业资格判断", "小型微利企业"),
    ]
    for t_label, e_label in applies_map:
        if _add_edge(theorems.get(t_label), entity_nodes.get(e_label), "applies_to", 0.9):
            edge_count += 1

    # 6. 补充缺失的边类型示例
    # contradicts: 定理之间的矛盾关系
    contradicts_map = [
        ("税收优惠组合策略评估", "小型微利企业资格判断"),
    ]
    for src, tgt in contradicts_map:
        if _add_edge(theorems.get(src), theorems.get(tgt), "contradicts", 0.5):
            edge_count += 1

    # supersedes: 定理的替代关系
    supersedes_map = [
        ("先进制造业留抵退税专项判断", "增量留抵退税资格判断"),
    ]
    for src, tgt in supersedes_map:
        if _add_edge(theorems.get(src), theorems.get(tgt), "supersedes", 0.85):
            edge_count += 1

    # triggers: 规则触发关系
    triggers_map = [
        ("进项税抵扣三条件判断", "不得抵扣进项税额判断"),
    ]
    for src, tgt in triggers_map:
        if _add_edge(theorems.get(src), theorems.get(tgt), "triggers", 0.7):
            edge_count += 1

    # affects: 跨域影响关系
    affects_map = [
        ("月工资个税计算", "社保缴费金额计算"),
    ]
    for src, tgt in affects_map:
        if _add_edge(theorems.get(src), theorems.get(tgt), "affects", 0.6):
            edge_count += 1

    # requires: 定理前置依赖
    requires_map = [
        ("年终奖个税优化方案对比", "月工资个税计算"),
    ]
    for src, tgt in requires_map:
        if _add_edge(theorems.get(src), theorems.get(tgt), "requires", 0.9):
            edge_count += 1

    # 7. sourced_from: axiom/theorem → regulation source
    # 创建法规源节点
    regulation_nodes = {}
    regulation_data = [
        ("《中华人民共和国增值税法》", "regulation", "B1", "增值税基本法律，规范增值税的征收管理"),
        ("《中华人民共和国企业所得税法实施条例》", "regulation", "B2", "企业所得税法实施细则，规定费用扣除标准和条件"),
        ("《中华人民共和国个人所得税法》", "regulation", "B3", "个人所得税基本法律"),
        ("《中华人民共和国社会保险法》", "regulation", "B9", "社会保险基本法律，规定社保缴费和管理要求"),
        ("《中华人民共和国发票管理办法》", "regulation", "B5", "发票管理法规"),
    ]
    for label, ntype, domain, definition in regulation_data:
        node = KgNode(
            label=label, node_type=ntype, definition=definition,
            domain_id=domain, source_batch_id="seed-v0.1",
            created_at=NOW, updated_at=NOW,
        )
        db.add(node)
        db.flush()
        regulation_nodes[label] = node

    sourced_from_map = [
        ("增值税进项税额抵扣基本规定", "《中华人民共和国增值税法》"),
        ("不得抵扣进项税额的情形", "《中华人民共和国增值税法》"),
        ("业务招待费支出扣除", "《中华人民共和国企业所得税法实施条例》"),
        ("广告费和业务宣传费扣除", "《中华人民共和国企业所得税法实施条例》"),
        ("综合所得个人所得税计算", "《中华人民共和国个人所得税法》"),
        ("社保缴费基数核定", "《中华人民共和国社会保险法》"),
        ("发票领用与开具基本规定", "《中华人民共和国发票管理办法》"),
    ]
    for a_label, r_label in sourced_from_map:
        if _add_edge(axioms.get(a_label), regulation_nodes.get(r_label), "sourced_from", 1.0):
            edge_count += 1

    # 8. is_a: entity type hierarchy（一般纳税人 is_a 企业, 小型微利企业 is_a 企业）
    is_a_map = [
        ("一般纳税人", "企业"),
        ("小型微利企业", "企业"),
    ]
    for sub_label, super_label in is_a_map:
        if _add_edge(entity_nodes.get(sub_label), entity_nodes.get(super_label), "is_a", 1.0):
            edge_count += 1

    db.flush()
    logger.info("插入 %d 条边", edge_count)


# ═══════════════════════════════════════════════
# 40 Knowledge Blocks（知识块）
# ═══════════════════════════════════════════════

BLOCK_DATA = [
    # ── A. 进项税抵扣 ──
    # (title, block_type, domain, cluster, content, credibility)
    ("进项税额抵扣全貌", "root", "B1", "B1_C02", "增值税进项税额抵扣体系总览：一般纳税人购进货物/服务/无形资产/不动产，取得合法扣税凭证，用于应税项目的进项税额可从销项税额中抵扣。核心判断三要素：纳税人身份 + 凭证合规 + 用途合规。", "theorem"),
    ("进项税额定义", "definition", "B1", "B1_C02", "进项税额是指纳税人购进货物、劳务、服务、无形资产、不动产，支付或者负担的增值税额。在增值税专用发票上会明确注明税额。", "corollary"),
    ("抵扣三条件详解", "rule", "B1", "B1_C02", "条件一：必须是一般纳税人（小规模纳税人不得抵扣进项税额）。条件二：取得合法扣税凭证（增值税专用发票、海关进口增值税专用缴款书、农产品收购发票等）。条件三：用于增值税应税项目（非简易计税/免税/集体福利/个人消费）。", "theorem"),
    ("常见可抵扣场景", "example", "B1", "B1_C02", "①购买原材料/商品专票 ②购买固定资产（设备/车辆）专票 ③接受服务（咨询/租赁/运输）专票 ④进口货物海关缴款书 ⑤购买农产品收购发票（9%计算抵扣）。", "corollary"),
    ("常见不得抵扣场景", "example", "B1", "B1_C02", "①用于简易计税项目的购进 ②用于免税项目的购进 ③用于集体福利的购进（食堂采购/员工体检）④用于个人消费的购进 ⑤非正常损失的购进货物。", "corollary"),
    ("混用分摊方法", "calc", "B1", "B1_C02", "当购进货物/服务既用于应税项目又用于免税项目时，按销售额比例分摊不得抵扣进项税额。公式：不得抵扣税额 = 当期进项税额 × (免税项目销售额 ÷ 全部销售额)。", "theorem"),
    ("虚开专票风险", "risk", "B1", "B1_C02", "虚开增值税专用发票属于违法犯罪，情节严重的处3年以上10年以下有期徒刑并处5万-50万罚金。企业应确保三流一致（合同流/资金流/发票流）。", "corollary"),
    ("专票认证操作流程", "step", "B1", "B1_C02", "Step1: 登录增值税发票综合服务平台 → Step2: 选择'发票抵扣勾选' → Step3: 查询未认证发票 → Step4: 勾选需认证发票 → Step5: 提交确认 → Step6: 次月申报时填报《增值税纳税申报表》。", "corollary"),

    # ── B. 费用税前扣除 ──
    ("税前扣除限额总览", "root", "B2", "B2_C06", "企业所得税四大费用扣除限额一览：业务招待费（60%/5‰孰低）、广告宣传费（15%/30%可结转）、职工福利费（14%不可结转）、职工教育经费（8%可结转）。", "theorem"),
    ("费用扣除通用原则", "definition", "B2", "B2_C06", "企业所得税前扣除费用必须满足三性原则：真实性（实际发生）、相关性（与经营有关）、合理性（符合经营常规）。凭证要求：发票+合同/协议+内部审批单+银行付款凭证。", "corollary"),
    ("招待费扣除计算示例", "example", "B2", "B2_C06", "某公司年收入1000万，招待费实际发生20万。扣除上限：min(20万×60%=12万, 1000万×5‰=5万)=5万。需纳税调增：20万-5万=15万。", "corollary"),
    ("广告宣传费扣除计算示例", "example", "B2", "B2_C06", "某公司年收入1000万，广告费实际发生200万。扣除上限：1000万×15%=150万。当年可扣150万，剩余50万结转以后年度扣除。", "corollary"),
    ("福利费范围清单", "definition", "B2", "B2_C06", "职工福利费范围：①职工食堂经费补贴 ②职工交通补贴 ③职工卫生保健/供暖费补贴 ④丧葬补助费/抚恤费 ⑤职工困难补助 ⑥离退休统筹外费用。注意：全员性旅游、商业保险不属于福利费。", "corollary"),
    ("招待费与广告费边界", "rule", "B2", "B2_C06", "区分要点：①招待费 = 招待外部客户/供应商发生的费用（餐饮/住宿/礼品）②广告费 = 面向不特定公众推广产品/品牌的费用。容易混淆：展会期间宴请客户 = 招待费，参展摊位搭建费 = 广告费。", "theorem"),
    ("费用扣除申报注意事项", "risk", "B2", "B2_C06", "风险点：①招待费超限未调增 → 补税+滞纳金 ②误将招待费做广告费全额扣除 → 被稽查后补税 ③会议费无佐证材料 → 被重新定性为招待费。建议：大额会议费单独建台账，保留会议通知+签到表+会议纪要。", "corollary"),
    ("招待费跨年调整处理", "step", "B2", "B2_C06", "Step1: 汇算清缴时计算实际扣除限额 → Step2: 填报A105000纳税调整表（第15行业务招待费）→ Step3: 填写账载金额(实际发生额) → Step4: 填写税收金额(限额) → Step5: 系统自动计算调增金额。", "corollary"),

    # ── C. 薪酬个税社保 ──
    ("薪酬个税总览", "root", "B3", "B3_C08", "员工薪酬涉税全景：工资薪金个税（累计预扣法）+ 社保公积金（缴费基数×费率）+ 年终奖（单独/合并选择）+ 专项附加扣除（子女教育/继续教育/大病医疗/房贷利息/住房租金/赡养老人/婴幼儿照护7项）。", "theorem"),
    ("累计预扣法详解", "calc", "B3", "B3_C08", "累计预扣法：本期应预扣预缴税额 = (累计收入 - 累计免税收入 - 累计减除费用 - 累计专项扣除 - 累计专项附加扣除 - 累计其他扣除) × 预扣率 - 速算扣除数 - 累计已预扣预缴税额。", "theorem"),
    ("社保费率和基数", "definition", "B9", "B9_C01", "社保各险种费率（以北京为例）：养老保险 24%（单位16%+个人8%）、医疗保险 12.8%（单位9.8%+个人2%+3元大病）、失业保险 1%（单位0.5%+个人0.5%）、工伤保险 0.2-1.9%（单位，浮动费率）、生育保险 0.8%（单位）。缴费基数上下限：当地社平工资×60% ~ 社平工资×300%。", "corollary"),
    ("年终奖单独计税示例", "example", "B3", "B3_C08", "张三2026年终奖12万。单独计税：12万÷12=1万，对应月税率10%，速算扣除210。税额=12万×10%-210=11,790元。如并入综合所得（含年工资30万），按累计预扣法计算，选择税额低的方式。", "corollary"),
    ("个税申报流程", "step", "B3", "B3_C08", "Step1: 每月15日前通过自然人电子税务局（扣缴端）填报全员全额扣缴申报 → Step2: 填写《个人所得税扣缴申报表》→ Step3: 核对每位员工收入+扣除+税额 → Step4: 扣缴税款 → Step5: 保存申报记录备查。", "corollary"),
    ("社保漏缴/低缴风险", "risk", "B9", "B9_C01", "风险：①未按实际工资缴纳社保 → 补缴+滞纳金（日0.5‰）②试用期不缴社保 → 违规，仲裁必败 ③按最低基数全员缴纳 → 被稽查后补差额+罚款。建议：建立入职即缴社保制度，每年调整基数时核对实际工资。", "corollary"),

    # ── D. 发票合规 ──
    ("发票管理全生命周期", "root", "B5", "B5_C01", "发票全生命周期：领用（税务登记→票种核定→领购）→ 开具（发生经营→确认收入→开具发票）→ 交付（纸质邮寄/电子发送）→ 认证（360日内勾选确认）→ 存档（保存5年）。", "theorem"),
    ("发票内容完整性检查清单", "rule", "B5", "B5_C01", "专票必填：①购买方名称（全称）②纳税人识别号 ③地址电话 ④开户行及账号 ⑤货物/服务名称（带税收分类编码）⑥规格型号/单位/数量/单价 ⑦金额/税率/税额 ⑧开票人。普票可简化为①+②+⑤+⑦。", "theorem"),
    ("发票税率选择规则", "rule", "B5", "B5_C01", "一般纳税人适用税率：13%（货物/加工修理修配/有形动产租赁）、9%（不动产/建筑/交通/邮政/基础电信/农产品）、6%（现代服务/生活服务/金融/增值电信/无形资产）。小规模纳税人征收率：3%（减按1%至2027年底）/5%（不动产租赁/劳务派遣差额计税）。", "theorem"),
    ("红冲发票处理流程", "step", "B5", "B5_C01", "Step1: 确认需红冲原因（销货退回/开票有误/服务中止/折让）→ Step2: 开具《开具红字增值税专用发票信息表》→ Step3: 税局系统审核通过 → Step4: 凭信息表开具红字专票 → Step5: 账务冲减收入/销项税额 → Step6: 次月申报时填报红字发票金额。", "corollary"),
    ("走逃失联发票风险", "risk", "B5", "B5_C01", "取得走逃（失联）企业开具的专票，进项税额不得抵扣，已抵扣的需进项转出。如属善意取得（真实交易+不知对方走逃），可申请退还已转出税额但流程复杂。防范：合作前通过企查查/天眼查核查供应商工商状态。", "corollary"),
    ("电子发票归档合规", "rule", "B5", "B5_C01", "电子发票合规归档要求：①OFD/PDF格式原件存档 ②元数据完整（发票号码/代码/校验码）③建立电子发票台账 ④与记账凭证建立索引关系 ⑤存储期限不少于5年 ⑥防止篡改（使用电子签章验证）。", "theorem"),

    # ── E. 税收优惠发现 ──
    ("税收优惠全景", "root", "B2", "B2_C07", "中小企业常用税收优惠一览：①小型微利企业所得税优惠（实际税负5%）②研发费用加计扣除（100%/200%）③高新技术企业15%税率（需认定）④小规模纳税人增值税减免（月10万/季30万免税）⑤重点群体创业就业税收优惠 ⑥固定资产一次性扣除（单价≤500万）。", "theorem"),
    ("小型微利企业判定详解", "definition", "B2", "B2_C07", "小型微利企业三个硬指标（必须同时满足）：①年度应纳税所得额 ≤ 300万元 ②从业人数 ≤ 300人（全年季度平均值）③资产总额 ≤ 5000万元（全年季度平均值）。从业人数=年初+年末÷2，季度=季初+季末÷2。", "corollary"),
    ("税收优惠自动发现机制", "rule", "B2", "B2_C07", "YCA 自动扫描企业画像，匹配以下优惠条件：①年利润<300万+人数<300+资产<5000万 → 提醒小微优惠可用 ②行业属于制造业/科技服务业+有研发费用 → 提醒加计扣除 ③有出口业务 → 提醒出口退税 ④有残疾人就业 → 提醒加计扣除残疾人工资。", "theorem"),
    ("小微优惠与高新税率选择", "example", "B2", "B2_C07", "某公司年利润250万（正常25%税率=62.5万）。方案A：小微优惠 → 250万×25%×20% = 12.5万。方案B：高新15%税率 → 250万×15% = 37.5万。结论：小微优惠优于高新（仅限利润<300万场景）。", "corollary"),
    ("优惠叠加使用策略", "calc", "B2", "B2_C07", "可叠加组合：小微优惠 + 研发加计扣除（先加计扣除减少应税所得→再适用小微优惠税率）。不可叠加：高新15%税率 + 小微优惠（择一）。推荐路径：利润<300万时优先小微；利润>300万时高新15%税率+研发加计。", "theorem"),
    ("税收优惠适用风险", "risk", "B2", "B2_C07", "风险：①不符合条件但享受优惠 → 补税+滞纳金+罚款 ②行业分类错误 → 被认定不属于优惠范围 ③研发费用归集不准确 → 加计扣除被调减。建议：每年汇算前委托事务所出具专项审计报告，享受优惠前留存备查资料（如研发辅助账）。", "corollary"),

    # ── F. 留抵退税 ──
    ("留抵退税全景图", "root", "B1", "B1_C04", "增值税期末留抵退税双轨制：①普通留抵退税（39号公告）：增量留抵×进项构成比例×60%，需连续6个月增量>0且第6月≥50万。②先进制造业退税（15号公告）：全额退还增量留抵×进项构成比例×100%，无金额门槛，条件更宽松。", "theorem"),
    ("增量留抵税额定义", "definition", "B1", "B1_C04", "增量留抵税额 = 当期期末留抵税额 - 2019年3月31日期末留抵税额（基数基准日）。如当期期末留抵税额 ≤ 基准日留抵税额，则增量为0，不满足退税申请条件。", "corollary"),
    ("进项构成比例计算", "calc", "B1", "B1_C04", "进项构成比例 = (已抵扣的专票+海关缴款书+完税凭证注明的增值税额) ÷ 同期全部已抵扣进项税额。注意：通行费电子普票、旅客运输客票等计算抵扣的进项不计入分子，但计入分母。", "theorem"),
    ("留抵退税申请流程", "step", "B1", "B1_C04", "Step1: 纳税申报期内完成当期申报 → Step2: 登录电子税务局→退税→留抵退税 → Step3: 填写《退（抵）税申请表》→ Step4: 系统自动校验信用等级/36个月合规记录 → Step5: 税务机关审核（10个工作日内）→ Step6: 国库退库到企业账户。", "corollary"),
    ("留抵退税申请最佳时机", "example", "B1", "B1_C04", "某公司每月进项>销项，2026年6月累计留抵80万（2019年3月末留抵20万）。增量留抵=80万-20万=60万，满足连续6月>0且第6月≥50万条件。进项构成比=0.9，可退税额=60万×0.9×60%=32.4万。", "corollary"),
    ("留抵退税后遗症风险", "risk", "B1", "B1_C04", "风险：①退税后又发生退货/折让需补回已退税额 ②被稽查发现虚增进项骗取退税（属于骗税，刑事追诉）③退税后留抵余额归零，次月销项较大时可能形成大额应缴税款（资金准备不足的风险）。建议：退税后保留3-6个月运营资金储备。", "corollary"),
]


def _seed_blocks(db: Session):
    if db.query(KnowledgeBlock).count() > 0:
        return

    for title, block_type, domain, cluster, content, credibility in BLOCK_DATA:
        block = KnowledgeBlock(
            title=title,
            block_type=block_type,
            content=content,
            domain_id=domain,
            cluster_id=cluster,
            credibility=credibility,
            quality_score=4.0,
            source_batch_id="seed-v0.1",
            created_at=NOW,
            updated_at=NOW,
        )
        db.add(block)
    db.flush()
    logger.info("插入 %d 条 knowledge_blocks", len(BLOCK_DATA))


# ═══════════════════════════════════════════════
# 26 Derived Params（推算参数）
# ═══════════════════════════════════════════════

PARAM_DATA = [
    # B. 费用扣除
    ("招待费扣除比例", 0.60, "%", "actual_amount * 0.60", "B2_C06", "业务招待费发生额的扣除比例"),
    ("招待费收入上限比例", 0.005, "—", "annual_revenue * 0.005", "B2_C06", "业务招待费不超过销售收入的比例上限"),
    ("广告费扣除比例(一般)", 0.15, "—", "annual_revenue * 0.15", "B2_C06", "一般企业广告费扣除比例"),
    ("广告费扣除比例(特行)", 0.30, "—", "annual_revenue * 0.30", "B2_C06", "化妆品/医药/饮料制造企业广告费扣除比例"),
    ("福利费扣除比例", 0.14, "—", "total_salary * 0.14", "B2_C06", "职工福利费占工资总额扣除比例"),
    ("教育经费扣除比例(一般)", 0.08, "—", "total_salary * 0.08", "B2_C06", "一般企业职工教育经费扣除比例"),
    # C. 薪酬个税
    ("个税基本减除费用", 5000.00, "元/月", "5000 * months", "B3_C08", "个人所得税每月基本减除费用"),
    ("个税起征点年", 60000.00, "元/年", "60000", "B3_C08", "个人所得税年度减除费用"),
    ("社保缴费基数下限比例", 0.60, "—", "avg_salary * 0.60", "B9_C01", "社保缴费基数下限 = 社平工资 × 60%"),
    ("社保缴费基数上限比例", 3.00, "—", "avg_salary * 3.00", "B9_C01", "社保缴费基数上限 = 社平工资 × 300%"),
    ("养老保险费率(单位)", 0.16, "—", "base_salary * 0.16", "B9_C01", "养老保险单位缴费费率"),
    ("养老保险费率(个人)", 0.08, "—", "base_salary * 0.08", "B9_C01", "养老保险个人缴费费率"),
    ("医保费率(单位)", 0.098, "—", "base_salary * 0.098", "B9_C01", "医疗保险单位缴费费率（以北京为例）"),
    ("医保费率(个人)", 0.02, "—", "base_salary * 0.02", "B9_C01", "医疗保险个人缴费费率"),
    ("失业保险费率(单位)", 0.005, "—", "base_salary * 0.005", "B9_C01", "失业保险单位缴费费率"),
    # E. 税收优惠
    ("小微应纳税所得额上限", 3000000.00, "元/年", "3000000", "B2_C07", "小型微利企业年应纳税所得额上限"),
    ("小微从业人数上限", 300.00, "人", "300", "B2_C07", "小型微利企业从业人数上限"),
    ("小微资产总额上限", 50000000.00, "元", "50000000", "B2_C07", "小型微利企业资产总额上限"),
    ("小微应税所得减计比例", 0.25, "—", "taxable_income * 0.25", "B2_C07", "小型微利企业减按25%计入应纳税所得额"),
    ("小微优惠税率", 0.20, "—", "taxable_income * 0.20", "B2_C07", "小型微利企业20%税率"),
    ("高新优惠税率", 0.15, "—", "taxable_income * 0.15", "B2_C07", "高新技术企业15%优惠税率"),
    ("研发加计扣除比例", 1.00, "—", "r_and_d_expense * 1.00", "B2_C07", "研发费用加计扣除比例(100%)"),
    # F. 留抵退税
    ("留抵退税普通退还比例", 0.60, "—", "incremental_amount * 0.60", "B1_C04", "普通留抵退税可退还比例"),
    ("留抵退税先进制造退还比例", 1.00, "—", "incremental_amount * 1.00", "B1_C04", "先进制造业留抵退税可退还比例"),
    ("留抵退税金额门槛", 500000.00, "元", "500000", "B1_C04", "普通留抵退税第6个月增量留抵税额门槛"),
    # 发票
    ("专票认证期限", 360.00, "天", "360", "B5_C01", "增值税专用发票认证抵扣期限"),
]


def _seed_params(db: Session):
    if db.query(DerivedParam).count() > 0:
        return

    for name, value, unit, expression, cluster, description in PARAM_DATA:
        # 自动推断 effective_period：年终奖政策2027年底到期
        effective_period = None
        if "年终奖" in name:
            effective_period = "2024-01-01/2027-12-31"
        db.add(DerivedParam(
            name=name,
            value=value,
            unit=unit,
            expression=expression,
            description=description,
            effective_period=effective_period,
            block_id=None,  # MVP 阶段不关联 block
            source_batch_id="seed-v0.1",
            created_at=NOW,
            updated_at=NOW,
        ))
    db.flush()
    logger.info("插入 %d 条 derived_params", len(PARAM_DATA))


# ═══════════════════════════════════════════════
# 21 IF-THEN Rules
# ═══════════════════════════════════════════════

RULE_DATA = [
    # A. 进项税抵扣
    ("进项抵扣资格判断", "IF 一般纳税人 AND 取得合法扣税凭证 AND 用于应税项目 THEN 准予抵扣进项税额",
     '{"conditions": [{"field": "taxpayer_type", "op": "eq", "value": "general"}, {"field": "has_valid_certificate", "op": "eq", "value": true}, {"field": "use_for_taxable", "op": "eq", "value": true}]}',
     '{"conclusion": "准予抵扣进项税额", "action": "allow_deduction"}',
     "condition", "B1", "B1_C02", 10),
    ("不得抵扣判断", "IF 用于简易计税 OR 用于免税项目 OR 用于集体福利 OR 用于个人消费 THEN 进项税额不得抵扣，需做进项转出",
     '{"conditions": [{"field": "use_type", "op": "in", "value": ["simplified", "exempt", "welfare", "personal"]}]}',
     '{"conclusion": "进项税额不得抵扣", "action": "input_tax_transfer"}',
     "condition", "B1", "B1_C02", 10),
    ("混用分摊规则", "IF 购进既用于应税又用于免税 THEN 按销售额比例分摊不得抵扣部分",
     '{"conditions": [{"field": "mixed_use", "op": "eq", "value": true}]}',
     '{"conclusion": "按免税销售额占比分摊不得抵扣进项税", "formula": "non_deductible = total_input_tax * exempt_revenue / total_revenue"}',
     "calculation", "B1", "B1_C02", 5),
    # B. 费用扣除
    ("招待费限额判断", "IF 费用类型=业务招待费 THEN 税前扣除限额 = min(发生额×60%, 销售收入×5‰); 超出部分纳税调增",
     '{"conditions": [{"field": "expense_type", "op": "eq", "value": "business_entertainment"}]}',
     '{"conclusion": "按min(60%, 收入×5‰)限额扣除，超出纳税调增", "formula": "deductible = min(amount * 0.6, revenue * 0.005)", "adjustment": "tax_increase"}',
     "limit", "B2", "B2_C06", 10),
    ("广告费限额判断", "IF 费用类型=广告费和业务宣传费 AND 行业=一般 THEN 扣除限额 = 销售收入×15%; 超出结转下年",
     '{"conditions": [{"field": "expense_type", "op": "eq", "value": "advertising"}, {"field": "industry_type", "op": "eq", "value": "general"}]}',
     '{"conclusion": "按收入×15%限额扣除，超出结转下年", "formula": "deductible = min(amount, revenue * 0.15)", "carryforward": true}',
     "limit", "B2", "B2_C06", 10),
    ("福利费限额判断", "IF 费用类型=职工福利费 THEN 扣除限额 = 工资薪金总额×14%; 超出不得扣除",
     '{"conditions": [{"field": "expense_type", "op": "eq", "value": "employee_welfare"}]}',
     '{"conclusion": "按工资总额×14%限额扣除，超出不得扣除", "formula": "deductible = min(amount, total_salary * 0.14)", "carryforward": false}',
     "limit", "B2", "B2_C06", 10),
    ("教育经费限额判断", "IF 费用类型=职工教育经费 THEN 扣除限额 = 工资薪金总额×8%; 超出结转下年",
     '{"conditions": [{"field": "expense_type", "op": "eq", "value": "employee_education"}]}',
     '{"conclusion": "按工资总额×8%限额扣除，超出结转下年", "formula": "deductible = min(amount, total_salary * 0.08)", "carryforward": true}',
     "limit", "B2", "B2_C06", 10),
    ("费用凭证要求", "IF 费用需税前扣除 THEN 须有发票+合同+付款凭证; 缺一 → 提示凭证风险",
     '{"conditions": [{"field": "request_deduction", "op": "eq", "value": true}]}',
     '{"conclusion": "需要提供发票、合同、付款凭证，缺失任一项则提示风险", "required_docs": ["invoice", "contract", "payment_proof"]}',
     "condition", "B2", "B2_C06", 8),
    # C. 薪酬个税
    ("月工资个税计算规则", "IF 需要计算月工资个税 THEN 使用累计预扣法：应纳税所得额 = 累计收入-累计减除-累计扣除; 税额 = 应纳税额 - 已预缴",
     '{"conditions": [{"field": "calc_monthly_income_tax", "op": "eq", "value": true}]}',
     '{"conclusion": "使用累计预扣法", "formula": "tax = (cumulative_income - 5000 * months - cumulative_deductions) * rate - quick_deduction - paid"}',
     "calculation", "B3", "B3_C08", 10),
    ("社保缴费基数额规则", "IF 实际工资 < 社平×60% THEN 缴费基数 = 社平×60%; ELSE IF 实际工资 > 社平×300% THEN 缴费基数 = 社平×300%; ELSE 缴费基数 = 实际工资",
     '{"conditions": [{"field": "actual_salary", "op": "lt", "value": "avg_salary * 0.6"}, {"field": "actual_salary", "op": "gte", "value": "avg_salary * 0.6"}]}',
     '{"conclusion": "缴费基数按三档规则确定", "formula": "base = clamp(actual_salary, avg_salary * 0.6, avg_salary * 3.0)"}',
     "calculation", "B9", "B9_C01", 10),
    ("年终奖计税方式选择", "IF 有年终奖 THEN 计算单独计税税额和并入综合所得税额，取较低者; 提示: 政策截至2027年底",
     '{"conditions": [{"field": "has_annual_bonus", "op": "eq", "value": true}]}',
     '{"conclusion": "比较单独计税与合并计税，选择税额低的方式", "formula": "optimal = min(tax_separate, tax_merged)", "expiry": "2027-12-31"}',
     "calculation", "B3", "B3_C08", 8),
    ("社保基数调整提醒", "IF 时间=每年7月 THEN 提醒核对并调整社保缴费基数",
     '{"conditions": [{"field": "current_month", "op": "eq", "value": 7}]}',
     '{"conclusion": "提醒核对并调整社保缴费基数", "frequency": "annual"}',
     "time_limit", "B9", "B9_C01", 6),
    # D. 发票合规
    ("发票内容完整性检查", "IF 需要判断发票是否合规 THEN 检查(专票10项/普票4项); 任一项缺失 → 不合规",
     '{"conditions": [{"field": "check_invoice_compliance", "op": "eq", "value": true}]}',
     '{"conclusion": "检查发票内容完整性，专票10项/普票4项", "check_fields": {"special": ["buyer_name", "tax_id", "address_phone", "bank_account", "goods_name", "spec", "unit", "quantity", "amount", "issuer"], "general": ["buyer_name", "tax_id", "goods_name", "amount"]}}',
     "condition", "B5", "B5_C01", 10),
    ("专票认证时限提醒", "IF 专票距开票日期 > 330天 AND 状态=未认证 THEN 提醒: 即将逾期，请尽快认证",
     '{"conditions": [{"field": "days_since_issue", "op": "gt", "value": 330}, {"field": "status", "op": "eq", "value": "unverified"}]}',
     '{"conclusion": "即将逾期，请尽快认证", "urgency": "high"}',
     "time_limit", "B5", "B5_C01", 8),
    ("逾期发票处理", "IF 专票距开票日期 > 360天 AND 状态=未认证 THEN 标记逾期，需做进项税额转出处理",
     '{"conditions": [{"field": "days_since_issue", "op": "gt", "value": 360}, {"field": "status", "op": "eq", "value": "unverified"}]}',
     '{"conclusion": "已逾期，需做进项税额转出", "action": "input_tax_transfer"}',
     "condition", "B5", "B5_C01", 8),
    # E. 税收优惠
    ("小微优惠判定", "IF 年利润 ≤ 300万 AND 从业人数 ≤ 300 AND 资产总额 ≤ 5000万 THEN 适用小微优惠(实际税负5%)",
     '{"conditions": [{"field": "taxable_income", "op": "lte", "value": 3000000}, {"field": "employee_count", "op": "lte", "value": 300}, {"field": "total_assets", "op": "lte", "value": 50000000}]}',
     '{"conclusion": "适用小型微利企业优惠，实际税负5%", "effective_rate": 0.05, "formula": "tax = taxable_income * 0.25 * 0.20"}',
     "condition", "B2", "B2_C07", 10),
    ("研发加计判定", "IF 行业非负面清单 AND 有研发活动 AND 费用核算准确 THEN 适用100%加计扣除",
     '{"conditions": [{"field": "industry", "op": "not_in", "value": ["tobacco", "hospitality", "wholesale_retail", "real_estate", "leasing", "entertainment"]}, {"field": "has_r_and_d_activity", "op": "eq", "value": true}, {"field": "has_auxiliary_account", "op": "eq", "value": true}]}',
     '{"conclusion": "适用100%加计扣除", "super_deduction_rate": 1.0}',
     "condition", "B2", "B2_C07", 10),
    ("优惠叠加策略", "IF 同时满足小微和高新条件 THEN 利润<300万优先选择小微; 利润>300万选择高新15%税率+研发加计",
     '{"conditions": [{"field": "eligible_small_low_profit", "op": "eq", "value": true}, {"field": "eligible_high_tech", "op": "eq", "value": true}]}',
     '{"conclusion": "利润<300万选小微优惠，利润>300万选高新15%税率+研发加计", "strategy": "compare_and_pick_lower_tax"}',
     "condition", "B2", "B2_C07", 8),
    # F. 留抵退税
    ("普通留抵退税判定", "IF 连续6月增量留抵>0 AND 第6月增量≥50万 AND 信用等级A/B AND 无骗税记录 AND 无多次处罚 THEN 可申请留抵退税; 退税额=增量×进项构成比×60%",
     '{"conditions": [{"field": "consecutive_six_positive", "op": "eq", "value": true}, {"field": "month_six_amount", "op": "gte", "value": 500000}, {"field": "credit_rating", "op": "in", "value": ["A", "B"]}, {"field": "no_fraud_36m", "op": "eq", "value": true}, {"field": "no_penalty_twice_36m", "op": "eq", "value": true}]}',
     '{"conclusion": "可申请留抵退税", "formula": "refund = incremental_amount * input_ratio * 0.6", "refund_ratio": 0.6}',
     "condition", "B1", "B1_C04", 10),
    ("先进制造留抵退税判定", "IF 属于先进制造业 AND 增量留抵>0 AND 信用等级A/B THEN 可申请留抵退税; 退税额=增量×进项构成比×100%",
     '{"conditions": [{"field": "is_advanced_manufacturing", "op": "eq", "value": true}, {"field": "incremental_amount", "op": "gt", "value": 0}, {"field": "credit_rating", "op": "in", "value": ["A", "B"]}]}',
     '{"conclusion": "可申请留抵退税（全额退还）", "formula": "refund = incremental_amount * input_ratio * 1.0", "refund_ratio": 1.0}',
     "condition", "B1", "B1_C04", 10),
    ("留抵退税后监测", "IF 已办理留抵退税 AND 6个月内有销货退回 THEN 提醒可能需补回已退税额",
     '{"conditions": [{"field": "has_received_refund", "op": "eq", "value": true}, {"field": "has_sales_return_within_6m", "op": "eq", "value": true}]}',
     '{"conclusion": "提醒可能需补回已退税额", "action": "monitor_refund_clawback"}',
     "condition", "B1", "B1_C04", 8),
]


def _seed_rules(db: Session):
    if db.query(KgRule).count() > 0:
        return

    for name, desc, if_cond, then_conc, rule_type, domain, cluster, priority in RULE_DATA:
        db.add(KgRule(
            name=name,
            description=desc,
            if_condition=if_cond,
            then_conclusion=then_conc,
            rule_type=rule_type,
            domain_id=domain,
            priority=priority,
            source_batch_id="seed-v0.1",
            created_at=NOW,
            updated_at=NOW,
        ))
    db.flush()
    logger.info("插入 %d 条 kg_rules", len(RULE_DATA))


# ═══════════════════════════════════════════════
# CLI 入口
# ═══════════════════════════════════════════════

if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

    from app.db import init_db, Base
    from app.config import settings

    logging.basicConfig(level=logging.INFO)
    engine = init_db(settings.db_url(), echo=False)
    Base.metadata.create_all(bind=engine)

    from app.db import SessionLocal
    db = SessionLocal()
    try:
        seed(db)
        print("种子数据插入完成！")
    finally:
        db.close()
