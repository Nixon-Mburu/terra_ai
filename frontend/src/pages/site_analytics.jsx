import { useNavigate, useLocation } from 'react-router-dom'
import { useState, useEffect } from 'react'
import '../styles/DesignPage.css'

export default function SiteAnalyticsPage({ data, onBack }) {
  const navigate = useNavigate()
  const location = useLocation()
  const [assessment, setAssessment] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [coordinates, setCoordinates] = useState(null)

  const locationName = data?.location || 'Selected Site'

  useEffect(() => {
    // Get coordinates from multiple sources
    let lat = null, lon = null

    // Try from data prop first
    if (data?.latitude && data?.longitude) {
      lat = data.latitude
      lon = data.longitude
    }
    // Try from localStorage (fallback)
    else if (typeof window !== 'undefined') {
      try {
        const designData = JSON.parse(localStorage.getItem('designData') || '{}')
        lat = designData.lat || designData.latitude
        lon = designData.lon || designData.longitude
      } catch {}
    }

    if (lat && lon) {
      setCoordinates({ lat, lon })
      fetchAssessment(lat, lon)
    } else {
      setError('Location coordinates not available. Please go back and select a location.')
      setLoading(false)
    }
  }, [data])

  const fetchAssessment = async (lat, lon) => {
    try {
      setLoading(true)
      setError(null)

      const response = await fetch(
        `http://localhost:5000/api/site-assessment?lat=${lat}&lon=${lon}&buffer_km=${data?.buffer_km || 10}`
      )

      if (!response.ok) {
        throw new Error(`Assessment failed: ${response.statusText}`)
      }

      const result = await response.json()
      if (result.success) {
        setAssessment(result.assessment)
      } else {
        setError(result.error || 'Failed to get assessment')
      }
    } catch (err) {
      setError(err.message)
      console.error('Assessment fetch error:', err)
    } finally {
      setLoading(false)
    }
  }

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-KE', {
      style: 'currency',
      currency: 'KES',
      maximumFractionDigits: 0,
    }).format(value || 0)
  }

  const getSuitabilityColor = (score) => {
    if (score >= 85) return '#10b981' // green
    if (score >= 70) return '#3b82f6' // blue
    if (score >= 55) return '#f59e0b' // amber
    if (score >= 40) return '#ef4444' // red
    return '#7f1d1d' // dark red
  }

  const getSuitabilityBgColor = (score) => {
    if (score >= 85) return '#ecfdf5'
    if (score >= 70) return '#eff6ff'
    if (score >= 55) return '#fffbeb'
    if (score >= 40) return '#fef2f2'
    return '#fef2f2'
  }

  const RiskFactorCard = ({ violation }) => (
    <div style={{
      padding: '1rem',
      borderLeft: `4px solid ${violation.severity === 'critical' ? '#dc2626' : violation.severity === 'high' ? '#ea580c' : '#f59e0b'}`,
      backgroundColor: violation.severity === 'critical' ? '#fef2f2' : violation.severity === 'high' ? '#fef3c7' : '#fffbeb',
      borderRadius: '0.5rem',
      marginBottom: '0.75rem'
    }}>
      <div style={{ fontWeight: 600, fontSize: '0.95rem', marginBottom: '0.5rem' }}>
        {violation.severity === 'critical' ? '🚫' : violation.severity === 'high' ? '⚠️' : '⚡'} {violation.name}
      </div>
      <div style={{ fontSize: '0.85rem', color: '#666', marginBottom: '0.5rem' }}>{violation.description}</div>
      <div style={{ fontSize: '0.8rem', color: '#999' }}>Impact: -{violation.impact}%</div>
    </div>
  )

  const ComparisonExplanation = ({ assessment }) => {
    if (!assessment) return null

    return (
      <div className="stats-section" style={{ gridColumn: '1 / -1', backgroundColor: '#f0f9ff', borderLeft: '4px solid #3b82f6' }}>
        <div className="stats-section-title">🔍 Why This Site Over Others?</div>
        
        <div style={{ marginBottom: '1.5rem', padding: '1rem', backgroundColor: '#fff', borderRadius: '0.5rem' }}>
          <div style={{ fontWeight: 600, marginBottom: '0.75rem', fontSize: '0.95rem' }}>Scoring Logic:</div>
          <ul style={{ margin: '0', paddingLeft: '1.5rem', fontSize: '0.9rem', lineHeight: '1.6' }}>
            <li>
              <strong>Physical Assessment (35% weight):</strong> Score {assessment.component_scores?.physical_assessment?.score}/100
              <div style={{ fontSize: '0.85rem', color: '#666', marginTop: '0.25rem' }}>
                Evaluates elevation, terrain slope, flood risk, erosion, drainage, and buildability
              </div>
            </li>
            <li style={{ marginTop: '0.75rem' }}>
              <strong>Infrastructure Utilities (30% weight):</strong> Score {assessment.component_scores?.infrastructure_utilities?.score}/100
              <div style={{ fontSize: '0.85rem', color: '#666', marginTop: '0.25rem' }}>
                Proximity to hospitals, schools, transport networks, utilities, water supply
              </div>
            </li>
            <li style={{ marginTop: '0.75rem' }}>
              <strong>Environmental Risk (20% weight):</strong> Score {assessment.component_scores?.environmental_risk?.score}/100
              <div style={{ fontSize: '0.85rem', color: '#666', marginTop: '0.25rem' }}>
                Air quality, climate vulnerability, forest cover, disease vectors, environmental impact
              </div>
            </li>
            <li style={{ marginTop: '0.75rem' }}>
              <strong>Socioeconomic (15% weight):</strong> Score {assessment.component_scores?.socioeconomic?.score}/100
              <div style={{ fontSize: '0.85rem', color: '#666', marginTop: '0.25rem' }}>
                Population density, economic activity, labor market, tourism potential, security
              </div>
            </li>
          </ul>
        </div>

        <div style={{ padding: '1rem', backgroundColor: '#fff', borderRadius: '0.5rem' }}>
          <div style={{ fontWeight: 600, marginBottom: '0.75rem', fontSize: '0.95rem' }}>Overall Score Calculation:</div>
          <div style={{ fontSize: '0.9rem', fontFamily: 'monospace', backgroundColor: '#f3f4f6', padding: '0.75rem', borderRadius: '0.4rem' }}>
            <div>Physical: {assessment.component_scores?.physical_assessment?.score} × 0.35 = {assessment.component_scores?.physical_assessment?.contribution}</div>
            <div>Infrastructure: {assessment.component_scores?.infrastructure_utilities?.score} × 0.30 = {assessment.component_scores?.infrastructure_utilities?.contribution}</div>
            <div>Environmental: {assessment.component_scores?.environmental_risk?.score} × 0.20 = {assessment.component_scores?.environmental_risk?.contribution}</div>
            <div>Socioeconomic: {assessment.component_scores?.socioeconomic?.score} × 0.15 = {assessment.component_scores?.socioeconomic?.contribution}</div>
            <div style={{ borderTop: '1px solid #d1d5db', marginTop: '0.5rem', paddingTop: '0.5rem', fontWeight: 600 }}>
              = <span style={{ color: getSuitabilityColor(assessment.overall_suitability_score), fontSize: '1.1rem' }}>
                {assessment.overall_suitability_score}/100
              </span>
            </div>
          </div>
        </div>

        {assessment.risk_assessment?.critical_violations?.length > 0 && (
          <div style={{ marginTop: '1rem', padding: '1rem', backgroundColor: '#fef2f2', borderRadius: '0.5rem', borderLeft: '4px solid #dc2626' }}>
            <div style={{ fontWeight: 600, color: '#dc2626', marginBottom: '0.75rem' }}>🚫 Critical Violations:</div>
            <div style={{ fontSize: '0.9rem' }}>
              This site would have been rejected if it had critical constraints. None detected ✓
            </div>
          </div>
        )}
      </div>
    )
  }

  const SectionAssessmentLocation = () => (
    <div className="stats-section">
      <div className="stats-section-title">📍 Site Location</div>
      <div className="stat-row">
        <span className="stat-row-label">Latitude</span>
        <span className="stat-row-value" style={{ fontSize: '0.85rem' }}>{assessment?.location?.latitude?.toFixed(6) || '—'}</span>
      </div>
      <div className="stat-row">
        <span className="stat-row-label">Longitude</span>
        <span className="stat-row-value" style={{ fontSize: '0.85rem' }}>{assessment?.location?.longitude?.toFixed(6) || '—'}</span>
      </div>
      <div className="stat-row">
        <span className="stat-row-label">Analysis Radius</span>
        <span className="stat-row-value">{assessment?.buffer_km || 10} km</span>
      </div>
    </div>
  )

  const SectionOverallScore = () => (
    <div className="stats-section" style={{
      backgroundColor: getSuitabilityBgColor(assessment?.overall_suitability_score),
      borderLeft: `4px solid ${getSuitabilityColor(assessment?.overall_suitability_score)}`
    }}>
      <div className="stats-section-title">⭐ Overall Suitability</div>
      <div style={{ textAlign: 'center', margin: '1rem 0' }}>
        <div style={{
          fontSize: '3rem',
          fontWeight: 'bold',
          color: getSuitabilityColor(assessment?.overall_suitability_score)
        }}>
          {assessment?.overall_suitability_score}
        </div>
        <div style={{ fontSize: '1.2rem', fontWeight: 600, color: getSuitabilityColor(assessment?.overall_suitability_score) }}>
          {assessment?.suitability_level}
        </div>
      </div>
      <div className="stat-row">
        <span className="stat-row-label">Confidence Score</span>
        <span className="stat-row-value">{assessment?.confidence_score}%</span>
      </div>
      <div style={{ fontSize: '0.85rem', color: '#666', marginTop: '1rem', paddingTop: '1rem', borderTop: '1px solid #e5e7eb' }}>
        {assessment?.confidence_score >= 80 && '✓ High confidence in this assessment'}
        {assessment?.confidence_score >= 60 && assessment?.confidence_score < 80 && '⚠ Moderate confidence - some data gaps'}
        {assessment?.confidence_score < 60 && '⚠ Low confidence - significant data gaps, ground survey recommended'}
      </div>
    </div>
  )

  const SectionComponentScores = () => (
    <div className="stats-section" style={{ gridColumn: '1 / -1' }}>
      <div className="stats-section-title">📊 Component Breakdown</div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '1rem' }}>
        {assessment?.component_scores && Object.entries(assessment.component_scores).map(([key, component]) => (
          <div key={key} style={{
            padding: '1rem',
            backgroundColor: getSuitabilityBgColor(component.score),
            borderRadius: '0.5rem',
            borderLeft: `3px solid ${getSuitabilityColor(component.score)}`
          }}>
            <div style={{ fontWeight: 600, marginBottom: '0.5rem', fontSize: '0.95rem' }}>
              {key === 'physical_assessment' && '🏗️ Physical'}
              {key === 'infrastructure_utilities' && '🏢 Infrastructure'}
              {key === 'environmental_risk' && '🌍 Environmental'}
              {key === 'socioeconomic' && '👥 Socioeconomic'}
            </div>
            <div style={{ fontSize: '2rem', fontWeight: 'bold', color: getSuitabilityColor(component.score), marginBottom: '0.5rem' }}>
              {component.score}
            </div>
            <div style={{ fontSize: '0.8rem', color: '#666', marginBottom: '0.75rem' }}>
              Confidence: {component.confidence}%
            </div>
            <div style={{ fontSize: '0.8rem', color: '#999' }}>
              Weight: {(component.weight * 100).toFixed(0)}% (Contributes: {component.score * component.weight.toFixed(1)})
            </div>
          </div>
        ))}
      </div>
    </div>
  )

  const SectionRiskAssessment = () => (
    <div className="stats-section" style={{ gridColumn: '1 / -1' }}>
      <div className="stats-section-title">⚠️ Risk Assessment</div>
      
      {assessment?.risk_assessment?.critical_violations?.length > 0 ? (
        <div style={{ marginBottom: '1.5rem' }}>
          <div style={{ fontWeight: 600, color: '#dc2626', marginBottom: '1rem' }}>🚫 Critical Violations (Auto-Disqualify)</div>
          {assessment.risk_assessment.critical_violations.map((v, i) => (
            <RiskFactorCard key={i} violation={v} />
          ))}
        </div>
      ) : (
        <div style={{ padding: '1rem', backgroundColor: '#ecfdf5', borderRadius: '0.5rem', marginBottom: '1.5rem', borderLeft: '4px solid #10b981' }}>
          <div style={{ fontWeight: 600, color: '#10b981', marginBottom: '0.5rem' }}>✓ No Critical Violations</div>
          <div style={{ fontSize: '0.9rem', color: '#666' }}>Site passes all critical constraint checks</div>
        </div>
      )}

      {assessment?.risk_assessment?.high_risk_factors?.length > 0 && (
        <div style={{ marginBottom: '1.5rem' }}>
          <div style={{ fontWeight: 600, color: '#ea580c', marginBottom: '1rem' }}>⚠️ High-Risk Factors (Score Penalties)</div>
          {assessment.risk_assessment.high_risk_factors.map((v, i) => (
            <RiskFactorCard key={i} violation={v} />
          ))}
        </div>
      )}

      {assessment?.risk_assessment?.warnings?.length > 0 && (
        <div>
          <div style={{ fontWeight: 600, color: '#f59e0b', marginBottom: '1rem' }}>ℹ️ Warnings</div>
          {assessment.risk_assessment.warnings.map((warning, i) => (
            <div key={i} style={{
              padding: '0.75rem',
              backgroundColor: '#fffbeb',
              borderLeft: '3px solid #f59e0b',
              borderRadius: '0.4rem',
              fontSize: '0.9rem',
              marginBottom: '0.5rem'
            }}>
              {warning}
            </div>
          ))}
        </div>
      )}
    </div>
  )

  const SectionDataQuality = () => (
    <div className="stats-section" style={{ gridColumn: '1 / -1' }}>
      <div className="stats-section-title">📈 Data Quality & Confidence</div>
      
      <div style={{ marginBottom: '1rem', padding: '1rem', backgroundColor: '#f3f4f6', borderRadius: '0.5rem' }}>
        <div style={{ fontWeight: 600, marginBottom: '0.75rem' }}>Overall Confidence: {assessment?.confidence_score}%</div>
        <div style={{ width: '100%', height: '8px', backgroundColor: '#e5e7eb', borderRadius: '4px', overflow: 'hidden' }}>
          <div style={{
            height: '100%',
            width: `${assessment?.confidence_score || 0}%`,
            backgroundColor: getSuitabilityColor(assessment?.confidence_score),
            transition: 'width 0.3s ease'
          }} />
        </div>
      </div>

      {assessment?.data_quality?.gaps?.length > 0 && (
        <div style={{ padding: '1rem', backgroundColor: '#fef3c7', borderRadius: '0.5rem', marginBottom: '1rem', borderLeft: '3px solid #f59e0b' }}>
          <div style={{ fontWeight: 600, color: '#92400e', marginBottom: '0.75rem' }}>📍 Data Gaps Detected:</div>
          <ul style={{ margin: '0', paddingLeft: '1.5rem', fontSize: '0.9rem' }}>
            {assessment.data_quality.gaps.map((gap, i) => (
              <li key={i} style={{ marginBottom: '0.25rem' }}>{gap}</li>
            ))}
          </ul>
        </div>
      )}

      <div style={{ padding: '1rem', backgroundColor: '#f0f9ff', borderRadius: '0.5rem', borderLeft: '3px solid #3b82f6' }}>
        <div style={{ fontWeight: 600, marginBottom: '0.75rem' }}>🎯 Recommendation:</div>
        <div style={{ fontSize: '0.9rem' }}>{assessment?.data_quality?.recommendation}</div>
      </div>
    </div>
  )

  const SectionDetailedResults = () => {
    if (!assessment?.detailed_results) return null

    const { detailed_results } = assessment

    return (
      <div className="stats-section" style={{ gridColumn: '1 / -1', backgroundColor: '#f9fafb', borderLeft: '4px solid #6b7280' }}>
        <div className="stats-section-title">🔬 Detailed Component Analysis</div>
        
        <div style={{ display: 'grid', gap: '1.5rem' }}>
          {/* Physical */}
          {detailed_results.physical && (
            <details style={{ padding: '1rem', backgroundColor: '#fff', borderRadius: '0.5rem', border: '1px solid #e5e7eb' }}>
              <summary style={{ fontWeight: 600, cursor: 'pointer', color: '#1f2937' }}>
                🏗️ Physical Assessment Details
              </summary>
              <div style={{ marginTop: '1rem', fontSize: '0.9rem', maxHeight: '300px', overflowY: 'auto' }}>
                <pre style={{ backgroundColor: '#f3f4f6', padding: '0.75rem', borderRadius: '0.4rem', overflow: 'auto', fontSize: '0.8rem' }}>
                  {JSON.stringify(detailed_results.physical, null, 2)}
                </pre>
              </div>
            </details>
          )}

          {/* Infrastructure */}
          {detailed_results.infrastructure && (
            <details style={{ padding: '1rem', backgroundColor: '#fff', borderRadius: '0.5rem', border: '1px solid #e5e7eb' }}>
              <summary style={{ fontWeight: 600, cursor: 'pointer', color: '#1f2937' }}>
                🏢 Infrastructure Assessment Details
              </summary>
              <div style={{ marginTop: '1rem', fontSize: '0.9rem', maxHeight: '300px', overflowY: 'auto' }}>
                <pre style={{ backgroundColor: '#f3f4f6', padding: '0.75rem', borderRadius: '0.4rem', overflow: 'auto', fontSize: '0.8rem' }}>
                  {JSON.stringify(detailed_results.infrastructure, null, 2)}
                </pre>
              </div>
            </details>
          )}

          {/* Environmental */}
          {detailed_results.environmental && (
            <details style={{ padding: '1rem', backgroundColor: '#fff', borderRadius: '0.5rem', border: '1px solid #e5e7eb' }}>
              <summary style={{ fontWeight: 600, cursor: 'pointer', color: '#1f2937' }}>
                🌍 Environmental Assessment Details
              </summary>
              <div style={{ marginTop: '1rem', fontSize: '0.9rem', maxHeight: '300px', overflowY: 'auto' }}>
                <pre style={{ backgroundColor: '#f3f4f6', padding: '0.75rem', borderRadius: '0.4rem', overflow: 'auto', fontSize: '0.8rem' }}>
                  {JSON.stringify(detailed_results.environmental, null, 2)}
                </pre>
              </div>
            </details>
          )}

          {/* Socioeconomic */}
          {detailed_results.socioeconomic && (
            <details style={{ padding: '1rem', backgroundColor: '#fff', borderRadius: '0.5rem', border: '1px solid #e5e7eb' }}>
              <summary style={{ fontWeight: 600, cursor: 'pointer', color: '#1f2937' }}>
                👥 Socioeconomic Assessment Details
              </summary>
              <div style={{ marginTop: '1rem', fontSize: '0.9rem', maxHeight: '300px', overflowY: 'auto' }}>
                <pre style={{ backgroundColor: '#f3f4f6', padding: '0.75rem', borderRadius: '0.4rem', overflow: 'auto', fontSize: '0.8rem' }}>
                  {JSON.stringify(detailed_results.socioeconomic, null, 2)}
                </pre>
              </div>
            </details>
          )}
        </div>
      </div>
    )
  }

  const SectionRecommendations = () => (
    <div className="stats-section" style={{ gridColumn: '1 / -1', backgroundColor: '#f0fdf4' }}>
      <div className="stats-section-title">✨ Next Steps & Recommendations</div>
      <div style={{ display: 'grid', gap: '0.75rem' }}>
        {assessment?.recommendations?.map((rec, i) => (
          <div key={i} style={{
            padding: '0.75rem',
            backgroundColor: '#fff',
            borderRadius: '0.4rem',
            borderLeft: '3px solid #10b981',
            fontSize: '0.9rem',
            lineHeight: '1.5'
          }}>
            {rec}
          </div>
        ))}
      </div>
    </div>
  )

  if (loading) {
    return (
      <div style={{ minHeight: '100vh', background: '#fff', padding: '2rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ textAlign: 'center' }}>
          <div style={{ fontSize: '1.5rem', fontWeight: 600, marginBottom: '1rem' }}>📊 Running Site Analysis...</div>
          <div style={{ color: '#666' }}>Analyzing physical, infrastructure, environmental, and socioeconomic factors</div>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div style={{ 
        width: '100%',
        minHeight: '100vh', 
        background: '#fff', 
        padding: '2rem',
        boxSizing: 'border-box'
      }}>
        <div style={{ maxWidth: '1400px', margin: '0 auto' }}>
          <button className="btn btn-secondary btn-sm" onClick={onBack}>← Back</button>
          <div style={{ marginTop: '2rem', padding: '2rem', backgroundColor: '#fef2f2', borderLeft: '4px solid #dc2626', borderRadius: '0.5rem' }}>
            <div style={{ fontSize: '1.2rem', fontWeight: 600, color: '#dc2626', marginBottom: '0.5rem' }}>❌ Analysis Failed</div>
            <div style={{ color: '#666' }}>{error}</div>
            {coordinates && (
              <button className="btn btn-primary" onClick={() => fetchAssessment(coordinates.lat, coordinates.lon)} style={{ marginTop: '1rem' }}>
                Retry Analysis
              </button>
            )}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div style={{ 
      width: '100%',
      height: '100vh',
      background: '#fff', 
      padding: '2rem',
      boxSizing: 'border-box',
      overflowY: 'scroll',
      overflowX: 'hidden'
    }}>
      <style>{`
        div[style*="height: 100vh"][style*="overflowY: scroll"]::-webkit-scrollbar {
          width: 12px;
        }
        div[style*="height: 100vh"][style*="overflowY: scroll"]::-webkit-scrollbar-track {
          background: #f1f1f1;
        }
        div[style*="height: 100vh"][style*="overflowY: scroll"]::-webkit-scrollbar-thumb {
          background: #888;
          border-radius: 6px;
        }
        div[style*="height: 100vh"][style*="overflowY: scroll"]::-webkit-scrollbar-thumb:hover {
          background: #555;
        }
      `}</style>
      <div style={{ maxWidth: '1400px', margin: '0 auto' }}>
        <div style={{ display: 'flex', gap: '1rem', marginBottom: '2rem' }}>
          <button className="btn btn-secondary btn-sm" onClick={onBack}>← Back</button>
          <button className="btn btn-secondary btn-sm" onClick={() => navigate('/designpage')}>Design View</button>
          {coordinates && (
            <button className="btn btn-secondary btn-sm" onClick={() => fetchAssessment(coordinates.lat, coordinates.lon)}>🔄 Refresh Analysis</button>
          )}
        </div>

        <h1 style={{ margin: '0 0 0.5rem', fontSize: '2rem', fontWeight: 600, color: '#000' }}>
          Site Analysis Report
        </h1>
        <p style={{ margin: '0 0 2rem', fontSize: '0.95rem', color: '#666' }}>
          Comprehensive assessment for: {locationName}
        </p>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
          <SectionAssessmentLocation />
          <SectionOverallScore />
          <SectionComponentScores />
          <SectionRiskAssessment />
          <SectionDataQuality />
          <ComparisonExplanation assessment={assessment} />
          <SectionDetailedResults />
          <SectionRecommendations />
        </div>

        <div style={{ display: 'grid', gap: '1rem', marginTop: '2rem', marginBottom: '2rem' }}>
          <button 
            className="btn btn-secondary" 
            onClick={() => {
              const dataStr = JSON.stringify(assessment, null, 2)
              const dataBlob = new Blob([dataStr], { type: 'application/json' })
              const url = URL.createObjectURL(dataBlob)
              const link = document.createElement('a')
              link.href = url
              link.download = `assessment-${coordinates?.lat}-${coordinates?.lon}.json`
              link.click()
            }}
          >
            📊 Export JSON
          </button>
        </div>

        {/* Full Assessment JSON Section */}
        <div className="stats-section" style={{ gridColumn: '1 / -1', backgroundColor: '#f9fafb' }}>
          <div className="stats-section-title">📋 Full Assessment Data (Raw JSON)</div>
          <details style={{ cursor: 'pointer' }}>
            <summary style={{ fontWeight: 600, padding: '0.75rem', backgroundColor: '#fff', borderRadius: '0.4rem', marginBottom: '1rem' }}>
              Click to expand full raw assessment data
            </summary>
            <div style={{ marginTop: '1rem', maxHeight: '600px', overflowY: 'auto', backgroundColor: '#fff', padding: '1rem', borderRadius: '0.5rem', border: '1px solid #e5e7eb' }}>
              <pre style={{ fontSize: '0.7rem', fontFamily: 'monospace', color: '#1f2937', margin: '0', whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                {JSON.stringify(assessment, null, 2)}
              </pre>
            </div>
          </details>
        </div>
      </div>
    </div>
  )
}