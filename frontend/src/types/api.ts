// API 响应类型

export interface ApiResponse<T> {
  success: boolean
  data: T
  error?: { code: string; message: string }
}

export interface PaginatedResponse<T> {
  success: boolean
  data: T[]
  meta: { page: number; page_size: number; total: number }
}

// — Enterprise —

export interface Enterprise {
  id: number
  name: string
  tax_id?: string
  taxpayer_type: 'general' | 'small'
  industry?: string
  scale?: 'small' | 'medium' | 'large'
}

// — KG Node —

export interface KgNode {
  id: number
  label: string
  node_type: 'axiom' | 'theorem' | 'corollary'
  domain: string
  legal_ref?: string
  summary?: string
}

// — KG Edge —

export interface KgEdge {
  id: number
  source_id: number
  target_id: number
  edge_type: string
  weight: number
}

// — Knowledge Block —

export interface KnowledgeBlock {
  id: number
  block_type: 'root' | 'definition' | 'rule' | 'risk' | 'step' | 'template'
  title: string
  content: string
  domain: string
}

// — Search Result —

export interface SearchResult {
  id: number
  type: 'kg_node' | 'knowledge_block' | 'rule'
  node_type?: string
  block_type?: string
  title: string
  snippet: string
  domain: string
}

// — Decision Card —

export interface DecisionCardData {
  conclusion: 'red' | 'yellow' | 'green'
  title: string
  summary: string
  confidence: number
  coverage: number
  evidence_chain?: Evidence[]
  actions?: Action[]
  steps?: string[]
  risks?: string[]
  suggestion?: string
}

export interface Evidence {
  label: string
  type: 'axiom' | 'theorem' | 'param' | 'rule'
  snippet: string
}

// — Candidate —

export interface Candidate {
  id: number
  name: string
  entity_type: string
  confidence: number
  dual_status: 'match' | 'conflict' | 'partial'
  status: 'candidate' | 'pending_review' | 'approved' | 'rejected' | 'merged'
  source_span?: string
  model_a_output?: string
  model_b_output?: string
  chunk_id?: number
  source_file?: string
}

// — Staging Batch —

export interface Batch {
  batch_id: number
  candidate_count: number
  passed: number
  rejected: number
  risk_tier: 'low' | 'medium' | 'high' | 'critical'
  created_at: string
}

// — Action —

export interface ActionStep {
  step_number: number
  description: string
  auto_or_manual: 'auto' | 'manual'
}

export interface ActionPrecondition {
  condition: string
  required: boolean
}

export interface ActionEffect {
  entity_type: string
  field: string
  change: string
}

export interface ActionEvidence {
  document_type: string
  description: string
}

export interface Action {
  id: number
  action_type: 'declaration_adjustment' | 'tax_payment' | 'filing' | 'notification' | 'account_adjustment' | 'compliance_fix'
  trigger_rule_id?: number | null
  preconditions?: ActionPrecondition[] | null
  steps: ActionStep[]
  effects?: ActionEffect[] | null
  deadline?: string | null
  authority: 'auto' | 'accountant_confirm' | 'admin_approve'
  evidence_required?: ActionEvidence[] | null
  legal_basis_id?: number | null
  created_at?: string
  updated_at?: string
}

export interface Conflict {
  node_a: number
  node_b: number
  label_a: string
  label_b: string
  overlap: number
}

export interface TraversalResult {
  node_id: number
  depth: number
  nodes: KgNode[]
  edges: KgEdge[]
  params?: unknown[]
}
