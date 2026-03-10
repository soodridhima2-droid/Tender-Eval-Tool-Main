// src/components/UploadStep.tsx
import { useState } from "react";
import { Upload, FileText, AlertCircle } from "lucide-react";
import { supabase } from "../lib/supabase";
import axios from "axios";
import { processDocuments } from "../utils/fileProcessor";

interface UploadStepProps {
  onNext: (
    tenderFile: File,
    responseFile: File,
    tenderName: string,
    extractedData?: any,
    processedSpecs?: any[]
  ) => void;
  session: any;
}

export default function UploadStep({ onNext }: UploadStepProps) {
  const [tenderFile, setTenderFile] = useState<File | null>(null);
  const [responseFile, setResponseFile] = useState<File | null>(null);
  const [tenderName, setTenderName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const handleUploadAndNext = async () => {
    if (!tenderFile || !responseFile || !tenderName.trim()) {
      alert("Please complete all fields");
      return;
    }

    try {
      setUploading(true);
      setUploadError(null);

      /* ------------------------------- */
      /* Get Supabase session            */
      /* ------------------------------- */

      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.user) {
        throw new Error("User session not found");
      }

      const userId = session.user.id;

      /* ------------------------------- */
      /* Upload tender PDF               */
      /* ------------------------------- */

      const tenderPath = `tenders/user_${userId}/${Date.now()}_${tenderFile.name}`;

      const { error: tenderUploadError } = await supabase.storage
        .from("documents")
        .upload(tenderPath, tenderFile);

      if (tenderUploadError) throw tenderUploadError;

      /* ------------------------------- */
      /* Upload response PDF             */
      /* ------------------------------- */

      const responsePath = `responses/user_${userId}/${Date.now()}_${responseFile.name}`;

      const { error: responseUploadError } = await supabase.storage
        .from("documents")
        .upload(responsePath, responseFile);

      if (responseUploadError) throw responseUploadError;

      /* ------------------------------- */
      /* Save metadata in DB             */
      /* ------------------------------- */

      const { error: dbError } = await supabase.from("bids").insert({
        user_id: userId,
        tender_name: tenderName,
        tender_file_path: tenderPath,
        response_file_path: responsePath,
        created_at: new Date().toISOString(),
      });

      if (dbError) throw dbError;

      /* ------------------------------- */
      /* Create signed URLs              */
      /* ------------------------------- */

      const { data: tenderSigned } = await supabase.storage
        .from("documents")
        .createSignedUrl(tenderPath, 3600);

      const { data: responseSigned } = await supabase.storage
        .from("documents")
        .createSignedUrl(responsePath, 3600);

      if (!tenderSigned?.signedUrl || !responseSigned?.signedUrl) {
        throw new Error("Signed URL generation failed");
      }

      console.log("Tender URL:", tenderSigned.signedUrl);
      console.log("Response URL:", responseSigned.signedUrl);

      /* ------------------------------- */
      /* Call backend extraction         */
      /* ------------------------------- */

      const backendUrl = "http://localhost:8000/extract/";

      const extractResponse = await axios.post(backendUrl, {
        tender_url: tenderSigned.signedUrl,
        response_url: responseSigned.signedUrl,
      });

      const extracted = extractResponse.data || [];

      console.log("Backend extraction result:", extracted);

      /* ------------------------------- */
      /* Process extracted data          */
      /* ------------------------------- */

      const processedSpecs = await processDocuments(
        tenderFile,
        responseFile,
        userId,
        extracted
      );

      console.log("Processed specs:", processedSpecs);

      /* ------------------------------- */
      /* Format data for JsonStep        */
      /* ------------------------------- */

      const formattedExtractedData = {
        tender: {
          extracted_rows: extracted.length,
          extracted_data: extracted,
        },
        response: {
          extracted_rows: extracted.length,
          extracted_data: extracted,
        },
      };

      /* ------------------------------- */
      /* Move to next step               */
      /* ------------------------------- */

      onNext(
        tenderFile,
        responseFile,
        tenderName,
        formattedExtractedData,
        processedSpecs
      );
    } catch (err: any) {
      console.error("Upload / processing failed:", err);

      setUploadError(err.message || "Processing failed");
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
            <p className="text-gray-400 text-lg">
              Tender Evaluation System
            </p>
          </div>
        </div>

        {uploadError && (
          <div className="mb-6 p-5 bg-red-900/50 border border-red-700 rounded-lg flex items-start gap-3">
            <AlertCircle className="w-6 h-6 text-red-400 mt-0.5" />
            <p className="text-red-200">{uploadError}</p>
          </div>
        )}

        <div className="flex justify-end">
          <button
            onClick={handleUploadAndNext}
            disabled={!canProceed || uploading}
            className={`px-10 py-4 text-lg font-semibold rounded-lg transition-all ${
              canProceed && !uploading
                ? "bg-blue-600 hover:bg-blue-700"
                : "bg-gray-700 text-gray-400 cursor-not-allowed"
            }`}
          >
            {uploading
              ? "Uploading & Processing..."
              : "Upload & Continue →"}
          </button>
        </div>
      </div>
    </div>
  );
}

