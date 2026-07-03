// .claude/workflows/adversarial-review.js
// 触发: Ralph Loop 编码完成后自动调用 / Basic Loop 定时触发
// 依赖: Claude Dynamic Workflows (agent/parallel/pipeline API)

const { agent, parallel } = Claude.workflow;

/**
 * 对抗验证 Workflow：Builder 写代码 → review-guard 独立审查 → 决策
 *
 * 使用方式：
 *   1. 在 Claude Code 中: "Create a dynamic workflow using adversarial-review.js"
 *   2. 或 Ralph Loop 完成条件触发: 编码完成 → 调用此 workflow
 *
 * 关键设计：reviewer Agent 拥有独立上下文，不加载 builder 的对话历史
 */

// ============================================================
// 配置（按项目修改）
// ============================================================
const CONFIG = {
  project: "{{项目名}}",
  reviewChecklist: "docs/审查要点_{{项目名}}.md",
  fallbackChecklist: "docs/审查要点.md",
  requirements: "docs/结构化需求文档.md",
  architecture: "docs/技术架构设计方案.md",
  standards: "docs/编码规范与约束.md",
};

// ============================================================
// Step 1: Builder Agent — 执行编码任务
// ============================================================
async function build(task) {
  return await agent({
    name: "builder",
    prompt: `你是项目 ${CONFIG.project} 的开发者。

任务: ${task.description}
交付物: ${task.deliverables.join(", ")}
验收标准: ${task.acceptance_criteria.join("\n- ")}

要求:
1. 严格遵循 ${CONFIG.standards} 中的编码规范
2. 遵循 ${CONFIG.architecture} 中的架构设计
3. 每个函数必须有类型注解和 docstring
4. 完成后输出 BUILD_COMPLETE`,
    context: {
      requirements: CONFIG.requirements,
      architecture: CONFIG.architecture,
      standards: CONFIG.standards,
    },
  });
}

// ============================================================
// Step 2: review-guard Agent — 独立审查（独立上下文！）
// ============================================================
async function review(deliverables, stepNumber) {
  return await agent({
    name: "review-guard",
    prompt: `你是项目 ${CONFIG.project} 的独立审查员。
你与编写代码的 Agent 完全独立，拥有独立的分析上下文。

## 审查任务
审查以下 Step ${stepNumber} 交付物，按审查清单逐项检查。

## 交付物
${deliverables.map((d) => `- ${d.path}:\n${d.content}`).join("\n\n")}

## 审查要求
1. 逐项对照审查清单检查（${CONFIG.reviewChecklist}，如不存在则用 ${CONFIG.fallbackChecklist}）
2. 做交叉审核：交付物之间的参数、接口、数据流是否一致
3. 做代码验证：引用的模块/函数/接口是否真实存在
4. 输出 6 段式审查报告:
   - 一、修复确认（如有多轮审查）
   - 二、验证详情（P0 问题逐项展开）
   - 三、新增问题清单（P0/P1/P2 分级）
   - 四、质量评估
   - 五、收敛判定（✅可推进 / ⚠️需再修 / ❌不可推进）
   - 六、下一步建议

## 问题分级
- P0 阻塞: 不修则下游完全无法工作
- P1 重要: 可工作但不可靠/有风险
- P2 改善: 建议项

## 收敛标准
- P0 = 0 且 P1 ≤ 2 → ✅ 可推进
- P0 ≥ 1 → ❌ 不可推进

输出你的审查报告。`,
    context: {
      checklist: CONFIG.reviewChecklist,
      requirements: CONFIG.requirements,
      architecture: CONFIG.architecture,
      // 关键：不加载 Builder 的对话历史
      // 关键：不加载 Builder 的实现推理
      // review-guard 只基于交付物和审查标准做出独立判断
    },
  });
}

// ============================================================
// Step 3: 决策 — 根据审查结果决定下一步
// ============================================================
function decide(reviewReport) {
  const p0Count = (reviewReport.match(/P0[：:]\s*(\d+)/) || [0, 0])[1];
  const p1Count = (reviewReport.match(/P1[：:]\s*(\d+)/) || [0, 0])[1];

  if (parseInt(p0Count) === 0 && parseInt(p1Count) <= 2) {
    return {
      status: "PASS",
      action: "auto_confirm",
      message: `审查通过 ✅ | P0:${p0Count} P1:${p1Count}`,
      report: reviewReport,
    };
  } else {
    return {
      status: "FIX_REQUIRED",
      action: "ralph_loop_fix",
      message: `需修复 ❌ | P0:${p0Count} P1:${p1Count}`,
      report: reviewReport,
    };
  }
}

// ============================================================
// 主流程
// ============================================================
export async function main(task) {
  console.log(`🔨 Builder: 开始执行 ${task.description}`);

  // Build
  const builderResult = await build(task);
  console.log(`✅ Builder: 完成`);

  // Review (independent agent)
  console.log(`🔍 review-guard: 开始独立审查`);
  const deliverables = extractDeliverables(builderResult, task);
  const reviewReport = await review(deliverables, task.step);
  console.log(`📋 review-guard: 审查完成`);

  // Decide
  const decision = decide(reviewReport);
  console.log(`${decision.status === "PASS" ? "✅" : "❌"} ${decision.message}`);

  return {
    builder: builderResult,
    review: reviewReport,
    decision: decision,
  };
}

// 从 Builder 输出中提取交付物内容
function extractDeliverables(builderResult, task) {
  return task.deliverables.map((path) => ({
    path: path,
    content: builderResult.outputs?.[path] || `[需要从文件系统读取: ${path}]`,
  }));
}

// ============================================================
// 并行审查模式（多个交付物同时审查）
// ============================================================
export async function parallelReview(tasks) {
  // 并行 Build
  const buildResults = await parallel(
    tasks.map((t) => ({
      name: `build-${t.id}`,
      fn: () => build(t),
    }))
  );

  // 并行 Review（每个交付物独立的 review-guard）
  const reviewResults = await parallel(
    buildResults.map((br, i) => ({
      name: `review-${tasks[i].id}`,
      fn: () => review(extractDeliverables(br, tasks[i]), tasks[i].step),
    }))
  );

  return reviewResults.map((rr, i) => ({
    task: tasks[i].id,
    ...decide(rr),
  }));
}
