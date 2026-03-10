/*
  # Update Tender Specs Schema

  1. Modified Tables
    - `tender_specs`
      - Add `description` (text) - Item description
      - Add `match_status` (text) - MATCH, NO MATCH, or PARTIAL
      - Add `mismatch_factors` (text) - Description of mismatches
      - Drop `weight` column (no longer needed)

  2. Changes
    - Remove weight-based scoring
    - Add new output columns for dashboard display
*/

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name = 'tender_specs' AND column_name = 'description'
  ) THEN
    ALTER TABLE tender_specs ADD COLUMN description text;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name = 'tender_specs' AND column_name = 'match_status'
  ) THEN
    ALTER TABLE tender_specs ADD COLUMN match_status text DEFAULT 'PARTIAL';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name = 'tender_specs' AND column_name = 'mismatch_factors'
  ) THEN
    ALTER TABLE tender_specs ADD COLUMN mismatch_factors text DEFAULT '';
  END IF;

  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name = 'tender_specs' AND column_name = 'weight'
  ) THEN
    ALTER TABLE tender_specs DROP COLUMN weight;
  END IF;
END $$;