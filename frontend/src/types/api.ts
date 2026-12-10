export interface PropertyRecord {
  property_id: string;
  property_type: string;
  city: string;
  neighborhood?: string;
  location: string;
  area_sqm: number;
  bedrooms: number;
  bathrooms: number;
  floor_level?: number | null;
  year_built?: number | null;
  finishing_level?: string;
  construction_status?: string;
  asking_price_egp: number;
  asking_price_per_sqm_egp: number;
  seller_type?: string;
  view?: string;
  payment_method?: string;
  data_origin: 'real' | 'synthetic';
  is_synthetic: boolean;
  price_type?: string;
  data_source?: string;
  source_url?: string | null;
}

export interface AnalyzeRequestPayload {
  listing_id?: string;
  property_type?: string;
  city?: string;
  location?: string;
  area_sqm?: number;
  bedrooms?: number;
  bathrooms?: number;
  asking_price_egp?: number;
  finishing_level?: string;
  construction_status?: string;
  expected_monthly_rent_egp?: number;
  down_payment_pct?: number;
  interest_rate?: number;
  loan_term_years?: number;
}

export interface ComparableItem {
  comp_id: string;
  location?: string;
  city?: string | null;
  area_sqm: number;
  bedrooms: number;
  price_egp: number;
  price_per_sqm: number;
  similarity_score: number;
  weight?: number;
  why?: string;
}

export interface ScenarioItem {
  name: string;
  vacancy_rate: number;
  effective_gross_income_egp: number;
  noi_egp: number;
  annual_cash_flow_after_debt_egp: number;
  cap_rate_pct: number | null;
  cash_on_cash_pct: number | null;
}

export interface AnalysisResult {
  status: string;
  analysis_id: string;
  listing_id: string;
  property_summary: {
    listing_id: string;
    property_type: string;
    city?: string | null;
    location: string;
    area_sqm: number;
    bedrooms: number;
    bathrooms: number;
    asking_price_egp: number;
    asking_price_per_sqm_egp: number;
    finishing_level?: string;
    construction_status?: string;
    is_verified_deed: boolean;
    is_synthetic: boolean;
    data_type?: string;
    source_reference?: string | null;
  };
  investment_verdict: {
    decision: 'BUY' | 'HOLD' | 'SELL';
    decision_score_0_100: number;
    confidence_score: number;
    risk_level: string;
    executive_summary: string;
    detailed_reasoning: {
      pillar_scores?: Record<string, number>;
      weights?: Record<string, number>;
      valuation_rationale?: string;
      market_rationale?: string;
    };
    expected_returns: Record<string, number | null>;
    suggested_negotiation_target_egp?: number | null;
    key_positive_drivers: string[];
    key_risk_drivers: string[];
    mitigation_steps: string[];
    structured_report: Record<string, unknown>;
  };
  analytical_evidence: {
    market_intelligence: {
      market_segment: string;
      location?: string;
      avg_price_per_sqm_egp: number;
      market_trend: string;
      quarterly_growth_rate_pct: number;
      price_growth_12m_pct?: number;
      price_cagr_3y_pct?: number;
      area_demand_level: string;
      demand_score_0_100?: number;
      market_volatility_score_0_100?: number;
      rental_yield_estimate?: string;
      key_amenities: string[];
      monthly_trend_series: Array<{
        month: string;
        avg_price_per_sqm_egp: number;
        price_index: number;
        demand_index: number;
        supply_index: number;
      }>;
      data_confidence: number;
      data_origin: string;
      notes?: string;
    } | null;
    comparables_valuation: {
      status: string;
      corpus: string;
      scope: string;
      matched_comps_count: number;
      estimated_fair_market_value_egp: number;
      comp_avg_price_per_sqm_egp: number;
      value_range_low_egp?: number | null;
      value_range_high_egp?: number | null;
      price_discrepancy_pct: number;
      valuation_signal?: string | null;
      comparables_summary: ComparableItem[];
      confidence_score: number;
      confidence_label: string;
      explanation?: string;
      warnings: string[];
    } | null;
    financial_returns: {
      estimated_monthly_rent_egp: number;
      annual_gross_rent_egp: number;
      vacancy_rate: number;
      effective_rent_egp: number;
      annual_operating_expenses_egp: number;
      noi_egp: number;
      gross_rental_yield_pct: number;
      net_rental_yield_pct: number;
      estimated_annual_cashflow_egp: number;
      cap_rate_pct: number;
      cash_on_cash_roi_pct?: number | null;
      annual_debt_service_egp: number;
      cash_invested_egp?: number | null;
      dscr?: number | null;
      irr_5y_unlevered_pct?: number | null;
      irr_5y_levered_pct?: number | null;
      financing_type: string;
      scenario_analysis: ScenarioItem[];
      financial_data_type: string;
      assumptions_used: Record<string, unknown>;
    } | null;
    risk_assessment: {
      overall_risk_score: number;
      risk_score_0_100: number;
      risk_level: string;
      knockout_flag: boolean;
      legal_risk_status: string;
      developer_delivery_risk: string;
      liquidity_risk: string;
      dimensions: Record<string, number | null>;
      risk_flags: string[];
      mitigations: string[];
      risk_data_type: string;
    } | null;
  };
  transparency_and_audit: {
    data_quality_warnings: string[];
    assumptions_applied: Record<string, unknown>;
    execution_status_by_agent: Record<string, string>;
    retry_telemetry: Record<string, number>;
    errors_logged: Array<Record<string, unknown>>;
    timestamp_utc?: string | null;
  };
}

export interface RecentAnalysisSummary {
  analysis_id: string;
  listing_id: string;
  city?: string | null;
  location: string;
  property_type: string;
  area_sqm: number;
  asking_price_egp: number;
  decision: 'BUY' | 'HOLD' | 'SELL';
  decision_score: number;
  confidence_score: number;
  risk_level: string;
  estimated_fair_value_egp?: number | null;
  net_rental_yield_pct?: number | null;
  roi_pct?: number | null;
  created_at: string;
}

export interface DashboardSummary {
  dataset_counts: { total: number; real: number; synthetic: number };
  avg_asking_price_egp: number;
  median_asking_price_egp: number;
  avg_price_per_sqm_egp: number;
  median_price_per_sqm_egp: number;
  cities_covered: number;
  city_statistics: Array<{
    city: string;
    listings_count: number;
    avg_price_egp: number;
    avg_price_per_sqm_egp: number;
    median_price_per_sqm_egp: number;
  }>;
  property_type_statistics: Array<{
    property_type: string;
    count: number;
    avg_price_per_sqm_egp: number;
  }>;
  market_trends: Array<{
    month: string;
    avg_price_per_sqm_egp: number;
    price_index: number;
    demand_index: number;
    supply_index: number;
  }>;
  market_snapshots: Array<{
    city: string;
    location: string;
    avg_price_per_sqm_egp: number;
    demand_score: number;
    volatility_score: number;
    growth_12m_pct: number;
    cagr_3y_pct: number;
    base_gross_yield_pct: number;
  }>;
  investment_opportunities: Array<{
    property_id: string;
    city: string;
    location: string;
    property_type: string;
    area_sqm: number;
    asking_price_egp: number;
    asking_price_per_sqm_egp: number;
    estimated_monthly_rent_egp?: number;
    cap_rate_pct?: number;
    irr_5y_levered_pct?: number | null;
    discount_vs_city_pct?: number;
    risk_level: string;
    is_synthetic: boolean;
  }>;
  analyses_telemetry: {
    total_analyses_run: number;
    decision_distribution: Record<string, number>;
    risk_distribution: Record<string, number>;
  };
  recent_analyses: RecentAnalysisSummary[];
}

export interface DataQualityReport {
  generated_at_utc: string;
  total_records: number;
  real_records_count: number;
  synthetic_records_count: number;
  target_3000_met_with_real_alone: boolean;
  deduplication_and_filtering: Record<string, number>;
  outlier_analysis: Record<string, number>;
  real_records_with_mapped_city: number;
  real_records_city_coverage_pct: number;
  asking_price_summary_egp: Record<string, number>;
  price_per_sqm_summary_egp: Record<string, number>;
  city_distribution: Record<string, number>;
  property_type_distribution: Record<string, number>;
  data_provenance_notes: string[];
}
