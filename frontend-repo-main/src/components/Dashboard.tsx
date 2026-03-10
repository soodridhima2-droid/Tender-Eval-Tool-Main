import { RotateCcw } from 'lucide-react';
import { TenderEvaluation, Tender, TenderSpec, Flag } from '../types/tender';

interface DashboardProps {
  tender: Tender;
  evaluation: TenderEvaluation;
  specs: TenderSpec[];
  onReset: () => void;
}

export default function Dashboard({ tender, evaluation, specs, onReset }: DashboardProps) {
  const getMatchColor = (percentage: number) => {
    if (percentage >= 80) return 'text-green-400';
    if (percentage >= 60) return 'text-yellow-400';
    return 'text-red-400';
  };

  const getMatchBgColor = (percentage: number) => {
    if (percentage >= 80) return 'bg-green-500/20 border-green-500';
    if (percentage >= 60) return 'bg-yellow-500/20 border-yellow-500';
    return 'bg-red-500/20 border-red-500';
  };

  const getStatusBadgeColor = (status: string) => {
    switch (status) {
      case 'MATCH':
        return 'bg-green-500/20 text-green-300 border border-green-500/50';
      case 'NO MATCH':
        return 'bg-red-500/20 text-red-300 border border-red-500/50';
      case 'PARTIAL':
        return 'bg-yellow-500/20 text-yellow-300 border border-yellow-500/50';
      default:
        return 'bg-gray-500/20 text-gray-300 border border-gray-500/50';
    }
  };

  const getFlagIcon = (type: Flag['type']) => {
    switch (type) {
      case 'critical':
        return '🔴';
      case 'warning':
        return '🟡';
      case 'info':
        return '🔵';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-white">
      <div className="max-w-7xl mx-auto px-6 py-12">
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold mb-2">Evaluation Dashboard</h1>
            <p className="text-gray-400">Tender analysis and compliance overview</p>
            <div className="h-1 w-24 bg-blue-600 rounded-full mt-4"></div>
          </div>
          <button
            onClick={onReset}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-medium transition-colors flex items-center gap-2"
          >
            <RotateCcw className="w-4 h-4" />
            New Evaluation
          </button>
        </div>

        <div className="grid md:grid-cols-3 gap-6 mb-8">
          <div className="bg-gray-800 rounded-lg border border-gray-700 p-6">
            <p className="text-gray-400 text-sm font-medium mb-2">Tender Name</p>
            <p className="text-2xl font-bold">{tender.name}</p>
          </div>

          <div
            className={`rounded-lg border-2 p-6 ${getMatchBgColor(
              evaluation.overall_match_percentage
            )}`}
          >
            <p className="text-gray-300 text-sm font-medium mb-2">Overall Match Percentage</p>
            <p className={`text-4xl font-bold ${getMatchColor(evaluation.overall_match_percentage)}`}>
              {evaluation.overall_match_percentage.toFixed(2)}%
            </p>
          </div>

          <div className="bg-gray-800 rounded-lg border border-gray-700 p-6">
            <p className="text-gray-400 text-sm font-medium mb-2">Total Flags</p>
            <p className="text-4xl font-bold">{evaluation.flags.length}</p>
          </div>
        </div>

        <div className="bg-gray-800 rounded-lg border border-gray-700 mb-8 overflow-hidden">
          <div className="p-6 bg-gray-900/50 border-b border-gray-700">
            <h2 className="text-2xl font-bold">Evaluation Analysis</h2>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-700 bg-gray-900/50">
                  <th className="px-6 py-4 text-left text-sm font-semibold text-gray-300">
                    Description
                  </th>
                  <th className="px-6 py-4 text-center text-sm font-semibold text-gray-300">
                    Match %
                  </th>
                  <th className="px-6 py-4 text-center text-sm font-semibold text-gray-300">
                    Match Status
                  </th>
                  <th className="px-6 py-4 text-left text-sm font-semibold text-gray-300">
                    Mismatch Factors
                  </th>
                  <th className="px-6 py-4 text-left text-sm font-semibold text-gray-300">
                    Flags
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700">
                {specs.map((spec, index) => (
                  <tr
                    key={spec.id}
                    className="hover:bg-gray-900/30 transition-colors"
                  >
                    <td className="px-6 py-4">
                      <div>
                        <p className="font-medium text-white">{spec.description}</p>
                        <p className="text-xs text-gray-400 mt-1">Item {index + 1}</p>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-center">
                      <div className="flex items-center justify-center">
                        <span
                          className={`text-lg font-bold ${getMatchColor(spec.match_score)}`}
                        >
                          {spec.match_score.toFixed(2)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-center">
                      <span className={`inline-block px-3 py-1 rounded text-sm font-medium ${getStatusBadgeColor(spec.match_status)}`}>
                        {spec.match_status}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <p className="text-sm text-gray-300">
                        {spec.mismatch_factors || '—'}
                      </p>
                    </td>
                    <td className="px-6 py-4">
                      {evaluation.flags.filter((f) => f.spec_name === spec.spec_name).length >
                      0 ? (
                        <div className="flex items-center gap-2">
                          {evaluation.flags
                            .filter((f) => f.spec_name === spec.spec_name)
                            .map((flag, idx) => (
                              <span
                                key={idx}
                                title={flag.message}
                                className="cursor-help"
                              >
                                {getFlagIcon(flag.type)}
                              </span>
                            ))}
                        </div>
                      ) : (
                        <span className="text-green-400">✓</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {evaluation.flags.length > 0 && (
          <div className="bg-gray-800 rounded-lg border border-gray-700 mb-8">
            <div className="p-6 bg-gray-900/50 border-b border-gray-700">
              <h2 className="text-2xl font-bold">Issues & Flags</h2>
            </div>
            <div className="p-6 space-y-3">
              {evaluation.flags.map((flag, index) => {
                const bgColor =
                  flag.type === 'critical'
                    ? 'bg-red-500/10 border-red-500/30'
                    : flag.type === 'warning'
                    ? 'bg-yellow-500/10 border-yellow-500/30'
                    : 'bg-blue-500/10 border-blue-500/30';

                return (
                  <div
                    key={index}
                    className={`p-4 rounded-lg border ${bgColor} flex items-start gap-3`}
                  >
                    <span className="text-2xl mt-1">{getFlagIcon(flag.type)}</span>
                    <div className="flex-1">
                      <p className="font-medium capitalize mb-1">{flag.type}</p>
                      <p className="text-sm text-gray-300">{flag.message}</p>
                      {flag.spec_name && (
                        <p className="text-xs text-gray-400 mt-2">
                          Specification: {flag.spec_name}
                        </p>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        <div className="bg-gray-800 rounded-lg border border-gray-700 p-6">
          <h3 className="text-xl font-bold mb-6">Summary</h3>
          <div className="grid md:grid-cols-4 gap-6 text-sm">
            <div>
              <p className="text-gray-400 mb-2">Total Specifications</p>
              <p className="text-2xl font-bold text-white">{specs.length}</p>
            </div>
            <div>
              <p className="text-gray-400 mb-2">Compliance Status</p>
              <p
                className={`text-lg font-semibold ${
                  evaluation.overall_match_percentage >= 80
                    ? 'text-green-400'
                    : evaluation.overall_match_percentage >= 60
                    ? 'text-yellow-400'
                    : 'text-red-400'
                }`}
              >
                {evaluation.overall_match_percentage >= 80
                  ? 'Highly Compliant'
                  : evaluation.overall_match_percentage >= 60
                  ? 'Partially Compliant'
                  : 'Non-Compliant'}
              </p>
            </div>
            <div>
              <p className="text-gray-400 mb-2">Matched Items</p>
              <p className="text-2xl font-bold text-green-400">
                {specs.filter((s) => s.match_status === 'MATCH').length}
              </p>
            </div>
            <div>
              <p className="text-gray-400 mb-2">Evaluation Date</p>
              <p className="text-sm text-white">
                {new Date(evaluation.evaluated_at).toLocaleDateString('en-IN', {
                  year: 'numeric',
                  month: 'short',
                  day: 'numeric',
                })}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
