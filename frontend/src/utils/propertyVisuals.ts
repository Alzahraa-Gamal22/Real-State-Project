export function getPropertyImage(propertyType?: string | null): string {
  const low = (propertyType || '').toLowerCase();
  if (low.includes('villa')) return '/images/villa.jpg';
  if (low.includes('duplex')) return '/images/duplex.jpg';
  if (low.includes('studio')) return '/images/studio.jpg';
  if (low.includes('penthouse')) return '/images/penthouse.jpg';
  return '/images/apartment.jpg';
}

export function formatPropertyTitle(
  propertyType?: string | null,
  location?: string | null,
  city?: string | null
): string {
  const typeLabel = propertyType || 'Residential Unit';
  const hasLoc = location && location !== 'Unspecified';
  const hasCity = city && city !== 'Unspecified' && city !== 'Greater Cairo / Other';
  if (hasLoc && hasCity && !location.toLowerCase().includes(city.toLowerCase())) {
    return `${typeLabel} in ${location}, ${city}`;
  }
  return `${typeLabel} in ${hasLoc ? location : hasCity ? city : 'Greater Cairo'}`;
}

export type InvestorVerdict = 'BUY' | 'HOLD' | 'AVOID';

export function normalizeVerdict(decision?: string | null): InvestorVerdict {
  const up = (decision || '').toUpperCase();
  if (up === 'BUY') return 'BUY';
  if (up === 'HOLD' || up === 'NEGOTIATE') return 'HOLD';
  return 'AVOID';
}

export function verdictDescription(
  decision: InvestorVerdict,
  hasTargetPrice?: boolean
): { label: string; headline: string } {
  if (decision === 'BUY') {
    return { label: 'BUY', headline: 'Strong Risk-Adjusted Acquisition' };
  }
  if (decision === 'HOLD') {
    return {
      label: 'HOLD',
      headline: hasTargetPrice ? 'Hold & Negotiate Entry Price' : 'Borderline Return Profile',
    };
  }
  return { label: 'AVOID', headline: 'Capital Preservation Advised' };
}

export function explainRiskForInvestor(score1to10?: number | null, riskLevel?: string | null): string {
  const lvl = (riskLevel || 'Medium').toLowerCase();
  if (lvl === 'low' || (score1to10 !== undefined && score1to10 !== null && score1to10 < 3.5)) {
    return 'This property demonstrates a defensive risk profile with solid market liquidity and limited structural or legal friction. Standard title verification is still recommended before closing.';
  }
  if (lvl === 'high' || lvl === 'critical' || (score1to10 !== undefined && score1to10 !== null && score10OrMore(score1to10))) {
    return 'Elevated investment risk detected. Potential legal verification gaps, market volatility, or holding-cost pressures could impair expected returns unless priced at a substantial discount and resolved via formal due diligence.';
  }
  return 'Moderate investment risk typical of Egypt’s residential market. Returns depend on confirming legal registration, verifying achievable rent, and negotiating an entry price aligned with comparable properties.';
}

function score10OrMore(s: number): boolean {
  return s >= 6.5;
}

export function formatOriginBadge(isSynthetic?: boolean): string {
  return isSynthetic ? 'Market Benchmark' : 'Market Listing';
}
