/*
  # Tender Evaluation System Schema

  1. New Tables
    - `tenders`
      - `id` (uuid, primary key)
      - `name` (text) - Tender name
      - `tender_document` (text) - File path or content
      - `response_document` (text) - File path or content
      - `status` (text) - Current stage: 'uploaded', 'json_generated', 'evaluated'
      - `created_at` (timestamptz)
      - `updated_at` (timestamptz)
    
    - `tender_specs`
      - `id` (uuid, primary key)
      - `tender_id` (uuid, foreign key)
      - `spec_name` (text) - Specification name
      - `tender_value` (text) - Value from tender document
      - `response_value` (text) - Value from response document
      - `weight` (numeric) - Weight for this specification (default 1.0)
      - `match_score` (numeric) - Match percentage for this spec
      - `created_at` (timestamptz)
    
    - `tender_evaluations`
      - `id` (uuid, primary key)
      - `tender_id` (uuid, foreign key)
      - `overall_match_percentage` (numeric)
      - `flags` (jsonb) - Array of flag objects
      - `evaluated_at` (timestamptz)
      - `created_at` (timestamptz)

  2. Security
    - Enable RLS on all tables
    - Add policies for public access (no auth required for this demo)
*/

CREATE TABLE IF NOT EXISTS tenders (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  tender_document text,
  response_document text,
  status text DEFAULT 'uploaded',
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tender_specs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tender_id uuid REFERENCES tenders(id) ON DELETE CASCADE,
  spec_name text NOT NULL,
  tender_value text,
  response_value text,
  weight numeric DEFAULT 1.0,
  match_score numeric DEFAULT 0,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tender_evaluations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tender_id uuid REFERENCES tenders(id) ON DELETE CASCADE,
  overall_match_percentage numeric DEFAULT 0,
  flags jsonb DEFAULT '[]'::jsonb,
  evaluated_at timestamptz DEFAULT now(),
  created_at timestamptz DEFAULT now()
);

ALTER TABLE tenders ENABLE ROW LEVEL SECURITY;
ALTER TABLE tender_specs ENABLE ROW LEVEL SECURITY;
ALTER TABLE tender_evaluations ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Allow public read access to tenders"
  ON tenders FOR SELECT
  USING (true);

CREATE POLICY "Allow public insert to tenders"
  ON tenders FOR INSERT
  WITH CHECK (true);

CREATE POLICY "Allow public update to tenders"
  ON tenders FOR UPDATE
  USING (true)
  WITH CHECK (true);

CREATE POLICY "Allow public delete from tenders"
  ON tenders FOR DELETE
  USING (true);

CREATE POLICY "Allow public read access to tender_specs"
  ON tender_specs FOR SELECT
  USING (true);

CREATE POLICY "Allow public insert to tender_specs"
  ON tender_specs FOR INSERT
  WITH CHECK (true);

CREATE POLICY "Allow public update to tender_specs"
  ON tender_specs FOR UPDATE
  USING (true)
  WITH CHECK (true);

CREATE POLICY "Allow public delete from tender_specs"
  ON tender_specs FOR DELETE
  USING (true);

CREATE POLICY "Allow public read access to tender_evaluations"
  ON tender_evaluations FOR SELECT
  USING (true);

CREATE POLICY "Allow public insert to tender_evaluations"
  ON tender_evaluations FOR INSERT
  WITH CHECK (true);

CREATE POLICY "Allow public update to tender_evaluations"
  ON tender_evaluations FOR UPDATE
  USING (true)
  WITH CHECK (true);

CREATE POLICY "Allow public delete from tender_evaluations"
  ON tender_evaluations FOR DELETE
  USING (true);