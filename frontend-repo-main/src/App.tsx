// // src/App.tsx
// import { useState, useEffect } from 'react';
// import UploadStep from './components/UploadStep';
// import JsonStep from './components/JsonStep';
// import Dashboard from './components/Dashboard';
// import Login from './pages/Login';
// import { supabase } from './lib/supabase';
// import { Tender, TenderSpec, TenderEvaluation } from './types/tender';
// import { processDocuments } from './utils/fileProcessor'; // your fileProcessor

// type Step = 'upload' | 'json' | 'dashboard';

// function App() {
//   const [session, setSession] = useState<any>(null);
//   const [loadingAuth, setLoadingAuth] = useState(true);
//   const [currentStep, setCurrentStep] = useState<Step>('upload');
//   const [tender, setTender] = useState<Tender | null>(null);
//   const [specs, setSpecs] = useState<TenderSpec[]>([]);
//   const [evaluation, setEvaluation] = useState<TenderEvaluation | null>(null);
//   const [extractedData, setExtractedData] = useState<any>(null); // from /extract
//   const [loading, setLoading] = useState(false);

//   // Authentication setup
//   useEffect(() => {
//     // Check current session
//     supabase.auth.getSession().then(({ data: { session } }) => {
//       setSession(session);
//       setLoadingAuth(false);
//     });

//     // Listen for auth changes
//     const { data: listener } = supabase.auth.onAuthStateChange((_event, newSession) => {
//       setSession(newSession);
//       if (!newSession) {
//         // Reset on logout
//         setCurrentStep('upload');
//         setTender(null);
//         setSpecs([]);
//         setEvaluation(null);
//         setExtractedData(null);
//       }
//     });

//     return () => {
//       listener.subscription.unsubscribe();
//     };
//   }, []);

//   // Handle successful upload + extraction from UploadStep
//   const handleUpload = async (
//     tenderFile: File,
//     responseFile: File,
//     tenderName: string,
//     extractedDataFromBackend?: any // from /extract
//   ) => {
//     setLoading(true);
//     setExtractedData(extractedDataFromBackend);

//     try {
//       // 1. Insert tender record
//       const { data: newTender, error: tenderError } = await supabase
//         .from('tenders')
//         .insert({
//           title: tenderName,
//           tender_document: tenderFile.name,
//           response_document: responseFile.name,
//           status: 'uploaded',
//           user_id: session?.user?.id,
//         })
//         .select()
//         .single();

//       if (tenderError) throw tenderError;
//       if (!newTender) throw new Error('Failed to create tender');

//       setTender(newTender);

//       // 2. Process documents (your function) - pass extracted data
//       const processedSpecs = await processDocuments(
//         tenderFile,
//         responseFile,
//         newTender.id, // use the real tender ID
//         extractedDataFromBackend
//       );

//       // 3. Insert processed specs into tender_specs table
//       const { data: insertedSpecs, error: specsError } = await supabase
//         .from('tender_specs')
//         .insert(
//           processedSpecs.map((spec) => ({
//             tender_id: spec.tender_id,
//             spec_name: spec.spec_name,
//             description: spec.description,
//             tender_value: spec.tender_value,
//             response_value: spec.response_value,
//             match_score: spec.match_score,
//             match_status: spec.match_status,
//             mismatch_factor: spec.mismatch_factor,
//             created_at: spec.created_at,
//           }))
//         )
//         .select();

//       if (specsError) throw specsError;
//       if (!insertedSpecs) throw new Error('Failed to insert specs');

//       setSpecs(insertedSpecs);

//       // Move to JSON review step
//       setCurrentStep('json');

//     } catch (error: any) {
//       console.error('Error uploading / processing documents:', error);
//       alert('Failed to upload and process documents. Check console for details.');
//     } finally {
//       setLoading(false);
//     }
//   };

//   const handleJsonNext = () => {
//     // Move to dashboard (you can add evaluation logic here later)
//     setCurrentStep('dashboard');
//   };

//   const handleReset = () => {
//     setCurrentStep('upload');
//     setTender(null);
//     setSpecs([]);
//     setEvaluation(null);
//     setExtractedData(null);
//   };

//   // Loading states
//   if (loadingAuth) {
//     return (
//       <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
//         <div className="text-center">
//           <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
//           <p className="text-white text-lg">Checking authentication...</p>
//         </div>
//       </div>
//     );
//   }

//   if (!session) {
//     return <Login />;
//   }

//   if (loading) {
//     return (
//       <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
//         <div className="text-center">
//           <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
//           <p className="text-white text-lg">Processing your documents...</p>
//         </div>
//       </div>
//     );
//   }

//   return (
//     <>
//       {/* Header with user info */}
//       <div className="bg-gray-800 p-4 text-white flex justify-between items-center">
//         <div className="text-xl font-bold">ERNET Tender Evaluation System</div>
//         <div className="flex items-center gap-6">
//           <span className="text-gray-300">{session.user.email}</span>
//           <button
//             onClick={() => supabase.auth.signOut()}
//             className="px-5 py-2 bg-red-600 hover:bg-red-700 rounded-md transition"
//           >
//             Logout
//           </button>
//         </div>
//       </div>

//       {/* Main content */}
//       {currentStep === 'upload' && (
//         <UploadStep 
//           onNext={handleUpload} 
//           session={session}
//         />
//       )}

//       {currentStep === 'json' && tender && specs.length > 0 && (
//         <JsonStep
//           tenderId={tender.id}
//           specs={specs}
//           extractedData={extractedData} // pass backend extraction result
//           onNext={handleJsonNext}
//           onBack={() => setCurrentStep('upload')}
//         />
//       )}

//       {currentStep === 'dashboard' && tender && (
//         <Dashboard
//           tender={tender}
//           evaluation={evaluation}
//           specs={specs}
//           onReset={handleReset}
//         />
//       )}
//     </>
//   );
// }

// export default App;





// src/App.tsx
import { useState, useEffect } from 'react';
import UploadStep from './components/UploadStep';
import JsonStep from './components/JsonStep';
import Dashboard from './components/Dashboard';
import Login from './pages/Login';
import { supabase } from './lib/supabase';
import { Tender, TenderSpec, TenderEvaluation } from './types/tender';
import { processDocuments } from './utils/fileProcessor';

type Step = 'upload' | 'json' | 'dashboard';

function App() {
  const [session, setSession] = useState<any>(null);
  const [loadingAuth, setLoadingAuth] = useState(true);
  const [currentStep, setCurrentStep] = useState<Step>('upload');
  const [tender, setTender] = useState<Tender | null>(null);
  const [specs, setSpecs] = useState<TenderSpec[]>([]);
  const [evaluation, setEvaluation] = useState<TenderEvaluation | null>(null);
  const [extractedData, setExtractedData] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  // Authentication setup
  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session);
      setLoadingAuth(false);
    });

    const { data: listener } = supabase.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession);
      if (!newSession) {
        setCurrentStep('upload');
        setTender(null);
        setSpecs([]);
        setEvaluation(null);
        setExtractedData(null);
      }
    });

    return () => {
      listener.subscription.unsubscribe();
    };
  }, []);

  // Handle successful upload + extraction
  const handleUpload = async (
    tenderFile: File,
    responseFile: File,
    tenderName: string,
    extractedDataFromBackend?: any,
    processedSpecsFromUpload?: TenderSpec[]
  ) => {

    setLoading(true);
    setExtractedData(extractedDataFromBackend);

    try {
      // 1️⃣ Insert tender record
      const { data: newTender, error: tenderError } = await supabase
        .from('tenders')
        .insert({
          title: tenderName,
          tender_document: tenderFile.name,
          response_document: responseFile.name,
          status: 'uploaded',
          user_id: session?.user?.id,
        })
        .select()
        .single();

      if (tenderError) throw tenderError;
      if (!newTender) throw new Error('Failed to create tender');

      setTender(newTender);

      let processedSpecs: TenderSpec[] = [];

      // 2️⃣ Use specs from UploadStep if provided
      if (processedSpecsFromUpload && processedSpecsFromUpload.length > 0) {
        processedSpecs = processedSpecsFromUpload.map((spec) => ({
          ...spec,
          tender_id: newTender.id
        }));
      } else {
        processedSpecs = await processDocuments(
          tenderFile,
          responseFile,
          newTender.id,
          extractedDataFromBackend
        );
      }

      // 3️⃣ Insert specs into tender_specs table
      const { data: insertedSpecs, error: specsError } = await supabase
        .from('tender_specs')
        .insert(
          processedSpecs.map((spec) => ({
            tender_id: spec.tender_id,
            spec_name: spec.spec_name,
            description: spec.description,
            tender_value: spec.tender_value,
            response_value: spec.response_value,
            match_score: spec.match_score,
            match_status: spec.match_status,
            mismatch_factor: spec.mismatch_factor,
            created_at: spec.created_at,
          }))
        )
        .select();

      if (specsError) throw specsError;
      if (!insertedSpecs) throw new Error('Failed to insert specs');

      setSpecs(insertedSpecs);

      // Move to JSON review step
      setCurrentStep('json');

    } catch (error: any) {
      console.error('Error uploading / processing documents:', error);
      alert('Failed to upload and process documents. Check console for details.');
    } finally {
      setLoading(false);
    }
  };

  const handleJsonNext = () => {
    setCurrentStep('dashboard');
  };

  const handleReset = () => {
    setCurrentStep('upload');
    setTender(null);
    setSpecs([]);
    setEvaluation(null);
    setExtractedData(null);
  };

  // Loading states
  if (loadingAuth) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-white text-lg">Checking authentication...</p>
        </div>
      </div>
    );
  }

  if (!session) {
    return <Login />;
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-white text-lg">Processing your documents...</p>
        </div>
      </div>
    );
  }

  return (
    <>
      {/* Header */}
      <div className="bg-gray-800 p-4 text-white flex justify-between items-center">
        <div className="text-xl font-bold">ERNET Tender Evaluation System</div>

        <div className="flex items-center gap-6">
          <span className="text-gray-300">{session.user.email}</span>

          <button
            onClick={() => supabase.auth.signOut()}
            className="px-5 py-2 bg-red-600 hover:bg-red-700 rounded-md transition"
          >
            Logout
          </button>
        </div>
      </div>

      {/* Main content */}
      {currentStep === 'upload' && (
        <UploadStep
          onNext={handleUpload}
          session={session}
        />
      )}

      {currentStep === 'json' && tender && specs.length > 0 && (
        <JsonStep
          tenderId={tender.id}
          specs={specs}
          extractedData={extractedData}
          onNext={handleJsonNext}
          onBack={() => setCurrentStep('upload')}
        />
      )}

      {currentStep === 'dashboard' && tender && (
        <Dashboard
          tender={tender}
          evaluation={evaluation}
          specs={specs}
          onReset={handleReset}
        />
      )}
    </>
  );
}

export default App;

