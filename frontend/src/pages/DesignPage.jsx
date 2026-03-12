import '../styles/DesignPage.css'
import SatelliteViewer from '../components/SatelliteViewer'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'

export default function DesignPage({ data, onBack }) {
  const [designData, setDesignData] = useState(data)
  const [showAssessment, setShowAssessment] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    if (!designData) {
      const saved = localStorage.getItem('designData')
      if (saved) {
        setDesignData(JSON.parse(saved))
      }
    }
  }, [])

  if (!designData) return <div style={{ position: 'fixed', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}><div className="spinner"></div></div>

  const assessment = designData.siteAssessment
  const locationsAnalyzed = designData.locationsAnalyzed || 0
  
  const getScoreColor = (score) => {
    if (score >= 85) return '#10b981'
    if (score >= 70) return '#3b82f6'
    if (score >= 55) return '#f59e0b'
    if (score >= 40) return '#ef4444'
    return '#991b1b'
  }

  return (
    <div style={{ position: 'fixed', inset: 0, margin: 0, padding: 0, overflow: 'hidden' }}>
      <SatelliteViewer 
        lat={designData.lat} 
        lon={designData.lon} 
        assessment={assessment}
        bufferKm={designData.bufferKm}
      />
      
      {assessment && showAssessment && (
        <div style={{
          position: 'fixed',
          top: '20px',
          right: '20px',
          background: 'rgba(0, 0, 0, 0.9)',
          backdropFilter: 'blur(10px)',
          color: '#fff',
          padding: '24px',
          borderRadius: '16px',
          maxWidth: '380px',
          zIndex: 1000,
          boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
          border: '1px solid rgba(255,255,255,0.1)'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>
              🏆 Optimal Infrastructure Site
            </h3>
            <button
              onClick={() => setShowAssessment(false)}
              style={{
                background: 'none',
                border: 'none',
                color: '#999',
                fontSize: '20px',
                cursor: 'pointer',
                padding: '0 4px'
              }}
            >×</button>
          </div>
          
          {locationsAnalyzed > 0 && (
            <div style={{ marginBottom: '16px', padding: '12px', background: 'rgba(16, 185, 129, 0.15)', borderRadius: '10px', border: '2px solid rgba(16, 185, 129, 0.3)' }}>
              <div style={{ fontSize: '13px', color: '#10b981', fontWeight: 600, marginBottom: '6px' }}>
                ✓ OPTIMAL LOCATION IDENTIFIED
              </div>
              <div style={{ fontSize: '11px', color: 'rgba(255,255,255,0.7)' }}>
                📍 {assessment.location.latitude.toFixed(5)}°, {assessment.location.longitude.toFixed(5)}°
              </div>
              <div style={{ fontSize: '11px', color: 'rgba(255,255,255,0.6)', marginTop: '4px' }}>
                Selected from {locationsAnalyzed} locations analyzed
              </div>
            </div>
          )}
          
          <div style={{ marginBottom: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <span style={{ fontSize: '14px', color: '#999' }}>Overall Suitability</span>
              <span style={{ fontSize: '24px', fontWeight: 700, color: getScoreColor(assessment.overall_suitability_score) }}>
                {assessment.overall_suitability_score}/100
              </span>
            </div>
            <div style={{
              height: '8px',
              background: 'rgba(255,255,255,0.1)',
              borderRadius: '4px',
              overflow: 'hidden'
            }}>
              <div style={{
                height: '100%',
                width: `${assessment.overall_suitability_score}%`,
                background: getScoreColor(assessment.overall_suitability_score),
                transition: 'width 1s ease'
              }} />
            </div>
            <div style={{ marginTop: '8px', fontSize: '16px', fontWeight: 600, color: getScoreColor(assessment.overall_suitability_score) }}>
              {assessment.suitability_level}
            </div>
          </div>

          <div style={{ fontSize: '13px', color: '#ccc', marginBottom: '20px', lineHeight: '1.5' }}>
            {assessment.recommendation}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '16px' }}>
            <div style={{ padding: '12px', background: 'rgba(255,255,255,0.05)', borderRadius: '8px' }}>
              <div style={{ fontSize: '11px', color: '#999', marginBottom: '4px' }}>Physical</div>
              <div style={{ fontSize: '18px', fontWeight: 600, color: getScoreColor(assessment.component_scores.physical_assessment.score) }}>
                {assessment.component_scores.physical_assessment.score.toFixed(1)}
              </div>
              <div style={{ fontSize: '10px', color: '#666' }}>35% weight</div>
            </div>
            <div style={{ padding: '12px', background: 'rgba(255,255,255,0.05)', borderRadius: '8px' }}>
              <div style={{ fontSize: '11px', color: '#999', marginBottom: '4px' }}>Infrastructure</div>
              <div style={{ fontSize: '18px', fontWeight: 600, color: getScoreColor(assessment.component_scores.infrastructure_utilities.score) }}>
                {assessment.component_scores.infrastructure_utilities.score.toFixed(1)}
              </div>
              <div style={{ fontSize: '10px', color: '#666' }}>30% weight</div>
            </div>
            <div style={{ padding: '12px', background: 'rgba(255,255,255,0.05)', borderRadius: '8px' }}>
              <div style={{ fontSize: '11px', color: '#999', marginBottom: '4px' }}>Environmental</div>
              <div style={{ fontSize: '18px', fontWeight: 600, color: getScoreColor(assessment.component_scores.environmental_risk.score) }}>
                {assessment.component_scores.environmental_risk.score.toFixed(1)}
              </div>
              <div style={{ fontSize: '10px', color: '#666' }}>20% weight</div>
            </div>
            <div style={{ padding: '12px', background: 'rgba(255,255,255,0.05)', borderRadius: '8px' }}>
              <div style={{ fontSize: '11px', color: '#999', marginBottom: '4px' }}>Socioeconomic</div>
              <div style={{ fontSize: '18px', fontWeight: 600, color: getScoreColor(assessment.component_scores.socioeconomic.score) }}>
                {assessment.component_scores.socioeconomic.score.toFixed(1)}
              </div>
              <div style={{ fontSize: '10px', color: '#666' }}>15% weight</div>
            </div>
          </div>
        </div>
      )}

      {!showAssessment && (
        <button
          onClick={() => setShowAssessment(true)}
          style={{
            position: 'fixed',
            top: '20px',
            right: '20px',
            padding: '12px 20px',
            background: 'rgba(0, 0, 0, 0.8)',
            color: '#fff',
            border: '1px solid rgba(255,255,255,0.2)',
            borderRadius: '12px',
            fontSize: '14px',
            cursor: 'pointer',
            zIndex: 1000,
            backdropFilter: 'blur(10px)'
          }}
        >
          Show Assessment
        </button>
      )}

      <button
        onClick={() => navigate('/site-analytics')}
        style={{
          position: 'fixed',
          bottom: '40px',
          left: '50%',
          transform: 'translateX(-50%)',
          padding: '18px 60px',
          background: '#000',
          color: '#fff',
          border: '1px solid rgba(255,255,255,0.2)',
          borderRadius: '50px',
          fontSize: '17px',
          fontWeight: 500,
          cursor: 'pointer',
          zIndex: 1000,
          boxShadow: '0 4px 20px rgba(0,0,0,0.4)',
          transition: 'all 0.3s ease',
          minWidth: '280px'
        }}
        onMouseEnter={(e) => {
          e.target.style.background = '#1a1a1a'
          e.target.style.transform = 'translateX(-50%) scale(1.05)'
        }}
        onMouseLeave={(e) => {
          e.target.style.background = '#000'
          e.target.style.transform = 'translateX(-50%) scale(1)'
        }}
      >
        View Analytics →
      </button>
    </div>
  )
}
