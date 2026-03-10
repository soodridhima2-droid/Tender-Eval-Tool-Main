import { TenderSpec } from '../types/tender';

/**
 * Shape the raw backend /extract response into TenderSpec rows
 * ready for Supabase insert.
 *
 * Called by UploadStep as:
 *   processDocuments(tenderFile, responseFile, userId, extractResponse.data)
 *
 * tenderFile / responseFile are unused here (uploads already done in UploadStep),
 * but kept in the signature so the call site doesn't need to change.
 */
export async function processDocuments(
  _tenderFile: File,
  _responseFile: File,
  tenderId: string,
  extractedData: any[]
): Promise<Omit<TenderSpec, 'id' | 'created_at'>[]> {

  if (!extractedData || extractedData.length === 0) {
    throw new Error('No extracted data received from backend');
  }

  return extractedData.map((item: any) => ({
    tender_id:        tenderId,
    spec_name:        item.spec_name        ?? 'Unknown',
    description:      item.description      ?? item.spec_name ?? null,
    tender_value:     item.tender_value     ?? null,
    response_value:   item.response_value   ?? null,
    match_score:      typeof item.match_score === 'number' ? item.match_score : 0,
    match_status:     item.match_status     ?? 'NO MATCH',
    mismatch_factors: item.mismatch_factors ?? null,
  }));
}


/**
 * Recalculate flags and overall match percentage from scored specs.
 * Runs client-side — no backend call needed.
 */
export function calculateMatchScores(specs: TenderSpec[]): {
  updatedSpecs: TenderSpec[];
  overallMatch: number;
  flags: Array<{ type: 'critical' | 'warning' | 'info'; message: string; spec_name?: string }>;
} {
  const flags: Array<{ type: 'critical' | 'warning' | 'info'; message: string; spec_name?: string }> = [];

  const updatedSpecs = specs.map((spec) => {
    if (spec.match_status === 'NO MATCH' && spec.match_score < 60) {
      flags.push({
        type:      'critical',
        message:   spec.mismatch_factors ?? `Significant mismatch: ${spec.spec_name}`,
        spec_name: spec.spec_name,
      });
    } else if (spec.match_status === 'PARTIAL' && spec.match_score < 80) {
      flags.push({
        type:      'warning',
        message:   spec.mismatch_factors ?? `Minor deviation in ${spec.spec_name}`,
        spec_name: spec.spec_name,
      });
    }
    return spec;
  });

  const overallMatch =
    updatedSpecs.length > 0
      ? updatedSpecs.reduce((sum, s) => sum + s.match_score, 0) / updatedSpecs.length
      : 0;

  return { updatedSpecs, overallMatch, flags };
}