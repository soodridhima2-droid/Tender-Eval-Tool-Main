// src/components/UploadStep.tsx
import { useState } from 'react';
import { Upload, FileText, AlertCircle } from 'lucide-react';
import { supabase } from '../lib/supabase';
import axios from 'axios';
import { processDocuments } from '../utils/fileProcessor';  // Import the updated function

interface UploadStepProps {
  onNext: (
    tenderFile: File,
    responseFile: File,
    tenderName: string,
    extractedData?: any,      // from /extract
    processedSpecs?: any[]    // from processDocuments
  ) => void;
  session: any;
}

export default function UploadStep({ onNext, session }: UploadStepProps) {
  const [tenderFile, setTenderFile] = useState<File | null>(null);
  const [responseFile, setResponseFile] = useState<File | null>(null);
  const [tenderName, setTenderName] = useState('');
  const [dragOver, setDragOver] = useState<'tender' | 'response' | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const handleDrop = (e: React.DragEvent<HTMLDivElement>, type: 'tender' | 'response') => {
    e.preventDefault();
    setDragOver(null);
    const file = e.dataTransfer.files[0];
    if (file && file.type === 'application/pdf') {
      type === 'tender' ? setTenderFile(file) : setResponseFile(file);
    } else {
      alert('Please upload only PDF files');
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>, type: 'tender' | 'response') => {
    const file = e.target.files?.[0];
    if (file && file.type === 'application/pdf') {
      type === 'tender' ? setTenderFile(file) : setResponseFile(file);
    } else {
      alert('Please select a PDF file');
    }
  };

  const handleUploadAndNext = async () => {
    if (!tenderFile || !responseFile || !tenderName.trim()) {
      alert('Please complete all fields');
      return;
    }

    // Get fresh session
    const { data: { session: freshSession }, error: sessionErr } = await supabase.auth.getSession();

    if (sessionErr || !freshSession?.user) {
      alert('No active session. Please log in again.');
      return;
    }

    console.log('Fresh session found → user ID:', freshSession.user.id);

    setUploading(true);
    setUploadError(null);

    try {
      // 1. Upload tender
      const tenderPath = `tenders/user_${freshSession.user.id}/${Date.now()}_${tenderFile.name}`;
      const { data: tenderUploadData, error: tenderError } = await supabase.storage
        .from('documents')
        .upload(tenderPath, tenderFile, { upsert: false });

      if (tenderError) throw tenderError;
      console.log('Tender uploaded → path:', tenderUploadData?.path);

      // 2. Upload response
      const responsePath = `responses/user_${freshSession.user.id}/${Date.now()}_${responseFile.name}`;
      const { data: responseUploadData, error: responseError } = await supabase.storage
        .from('documents')
        .upload(responsePath, responseFile, { upsert: false });

      if (responseError) throw responseError;
      console.log('Response uploaded → path:', responseUploadData?.path);

      // 3. Save metadata to bids
      const { error: dbError } = await supabase.from('bids').insert({
        user_id: freshSession.user.id,
        tender_name: tenderName,
        tender_file_path: tenderPath,
        response_file_path: responsePath,
        created_at: new Date().toISOString(),
      });

      if (dbError) {
        console.error('Database insert failed:', dbError);
        throw dbError;
      }
      console.log('Database insert successful');

      // 4. Generate signed URLs
      const { data: tenderSigned, error: tenderSignError } = await supabase.storage
        .from('documents')
        .createSignedUrl(tenderPath, 3600);

      if (tenderSignError || !tenderSigned?.signedUrl) {
        throw new Error('Failed to create signed URL for tender');
      }

      const { data: responseSigned, error: responseSignError } = await supabase.storage
        .from('documents')
        .createSignedUrl(responsePath, 3600);

      if (responseSignError || !responseSigned?.signedUrl) {
        throw new Error('Failed to create signed URL for response');
      }

      console.log('Signed Tender URL:', tenderSigned.signedUrl);
      console.log('Signed Response URL:', responseSigned.signedUrl);

      // 5. Call backend extraction (once)
      const backendUrl = 'http://localhost:8000/extract/';  // local backend

      console.log("Calling backend:", backendUrl);
      const extractResponse = await axios.post(backendUrl, {
        tender_url: tenderSigned.signedUrl,
        response_url: responseSigned.signedUrl,
      });

      console.log('Backend extraction result:', extractResponse.data);

      // 6. Process the extracted data (no second backend call)
      const backendData = extractResponse.data.data || extractResponse.data;

      const processedSpecs = await processDocuments(
        tenderFile,
        responseFile,
        freshSession.user.id,
        backendData
      );

      console.log('Processed specs ready for insert:', processedSpecs);

      alert('Upload, extraction, and processing completed successfully!');

      // Pass everything to next step
      onNext(tenderFile, responseFile, tenderName, extractResponse.data, processedSpecs);

    } catch (err: any) {
      console.error('Upload / processing failed:', {
        message: err.message,
        code: err.code,
        response: err.response?.data,
        stack: err.stack,
      });
      setUploadError(err.message || 'Process failed – check console');
    } finally {
      setUploading(false);
    }
  };

  const canProceed = tenderFile && responseFile && tenderName.trim();

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-white py-12 px-6">
      <div className="max-w-6xl mx-auto">
        <div className="flex items-center gap-4 mb-10">
          <div className="w-14 h-14 bg-blue-600 rounded-xl flex items-center justify-center">
            <FileText className="w-8 h-8" />
          </div>
          <div>
            <h1 className="text-4xl font-bold">ERNET India</h1>
            <p className="text-gray-400 text-lg">Tender Evaluation System</p>
          </div>
        </div>

        <div className="mb-8">
          <label className="block text-lg font-medium mb-3">Tender Name</label>
          <input
            type="text"
            value={tenderName}
            onChange={(e) => setTenderName(e.target.value)}
            placeholder="Enter tender name or reference number..."
            className="w-full px-5 py-4 bg-gray-800 border border-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-white text-lg"
          />
        </div>

        {uploadError && (
          <div className="mb-6 p-5 bg-red-900/50 border border-red-700 rounded-lg flex items-start gap-3">
            <AlertCircle className="w-6 h-6 text-red-400 mt-0.5" />
            <p className="text-red-200">{uploadError}</p>
          </div>
        )}

        <div className="grid md:grid-cols-2 gap-10 mb-12">
          <div>
            <label className="block text-lg font-medium mb-4">Tender Document (PDF)</label>
            <div
              onDrop={(e) => handleDrop(e, 'tender')}
              onDragOver={(e) => { e.preventDefault(); setDragOver('tender'); }}
              onDragLeave={() => setDragOver(null)}
              className={`border-2 border-dashed rounded-xl p-10 text-center transition-all ${
                dragOver === 'tender' ? 'border-blue-500 bg-blue-500/10' : 'border-gray-600 bg-gray-800/50'
              }`}
            >
              <input
                type="file"
                accept=".pdf"
                onChange={(e) => handleFileSelect(e, 'tender')}
                className="hidden"
                id="tender-file"
              />
              <label htmlFor="tender-file" className="cursor-pointer">
                <Upload className="w-16 h-16 mx-auto mb-5 text-gray-400" />
                {tenderFile ? (
                  <div>
                    <p className="text-xl font-semibold">{tenderFile.name}</p>
                    <p className="text-gray-400">{(tenderFile.size / 1024 / 1024).toFixed(2)} MB</p>
                  </div>
                ) : (
                  <div>
                    <p className="text-xl">Drop your tender PDF here</p>
                    <p className="text-gray-500 mt-2">or click to browse</p>
                  </div>
                )}
              </label>
            </div>
          </div>

          <div>
            <label className="block text-lg font-medium mb-4">Your Response / Bid Document (PDF)</label>
            <div
              onDrop={(e) => handleDrop(e, 'response')}
              onDragOver={(e) => { e.preventDefault(); setDragOver('response'); }}
              onDragLeave={() => setDragOver(null)}
              className={`border-2 border-dashed rounded-xl p-10 text-center transition-all ${
                dragOver === 'response' ? 'border-blue-500 bg-blue-500/10' : 'border-gray-600 bg-gray-800/50'
              }`}
            >
              <input
                type="file"
                accept=".pdf"
                onChange={(e) => handleFileSelect(e, 'response')}
                className="hidden"
                id="response-file"
              />
              <label htmlFor="response-file" className="cursor-pointer">
                <Upload className="w-16 h-16 mx-auto mb-5 text-gray-400" />
                {responseFile ? (
                  <div>
                    <p className="text-xl font-semibold">{responseFile.name}</p>
                    <p className="text-gray-400">{(responseFile.size / 1024 / 1024).toFixed(2)} MB</p>
                  </div>
                ) : (
                  <div>
                    <p className="text-xl">Drop your response PDF here</p>
                    <p className="text-gray-500 mt-2">or click to browse</p>
                  </div>
                )}
              </label>
            </div>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            onClick={handleUploadAndNext}
            disabled={!canProceed || uploading}
            className={`px-10 py-4 text-lg font-semibold rounded-lg transition-all flex items-center gap-3 ${
              canProceed && !uploading
                ? 'bg-blue-600 hover:bg-blue-700 text-white'
                : 'bg-gray-700 text-gray-400 cursor-not-allowed'
            }`}
          >
            {uploading ? 'Uploading & Processing...' : 'Upload & Continue →'}
          </button>
        </div>
      </div>
    </div>
  );
}