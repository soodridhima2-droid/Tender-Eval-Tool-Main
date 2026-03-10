export interface Tender {
  id: string;
  name: string;
  tender_document: string | null;
  response_document: string | null;
  status: 'uploaded' | 'json_generated' | 'evaluated';
  created_at: string;
  updated_at: string;
}

export interface TenderSpec {
  id: string;
  tender_id: string;
  spec_name: string;
  description: string | null;
  tender_value: string | null;
  response_value: string | null;
  match_score: number;
  match_status: 'MATCH' | 'NO MATCH' | 'PARTIAL';
  mismatch_factors: string | null;
  created_at: string;
}

export interface TenderEvaluation {
  id: string;
  tender_id: string;
  overall_match_percentage: number;
  flags: Flag[];
  evaluated_at: string;
  created_at: string;
}

export interface Flag {
  type: 'critical' | 'warning' | 'info';
  message: string;
  spec_name?: string;
}
