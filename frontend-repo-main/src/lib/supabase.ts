import { createClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;

if (!supabaseUrl || !supabaseAnonKey) {
  throw new Error('Missing Supabase environment variables');
}

export const supabase = createClient(supabaseUrl, supabaseAnonKey);

/**
 * Upload a File to Supabase Storage and return a signed URL valid for 1 hour.
 * Files are stored under: tender-documents/<tenderId>/<filename>
 */
export async function uploadAndSign(file: File, tenderId: string): Promise<string> {
  const path = `${tenderId}/${file.name}`;

  const { error: uploadError } = await supabase.storage
    .from('tender-documents')
    .upload(path, file, { upsert: true });

  if (uploadError) throw uploadError;

  const { data, error: signError } = await supabase.storage
    .from('tender-documents')
    .createSignedUrl(path, 60 * 60); // 1 hour

  if (signError || !data?.signedUrl) throw signError ?? new Error('No signed URL returned');

  return data.signedUrl;
}