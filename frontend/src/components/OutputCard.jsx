import React from 'react'
import '../styles/components/OutputCard.css'


function OutputCard({ formData }) {
  return (
    <div className="output-card">
      <div className="output-card-header">
        <h2>Project Summary</h2>
      </div>
      <div className="output-card-content">
        {formData.projectName && (
          <div className="output-section">
            <h4>Name</h4>
            <p className="output-text">{formData.projectName}</p>
          </div>
        )}
        {formData.projectType && (
          <div className="output-section">
            <h4>Type</h4>
            <p className="output-text">{formData.projectType}</p>
          </div>
        )}
        {formData.location && (
          <div className="output-section">
            <h4>Location</h4>
            <p className="output-text">{formData.location}</p>
          </div>
        )}
        <div className="output-specs">
          <div className="spec-item">
            <span className="spec-label">Budget</span>
            <span className="spec-value">KES {(formData.budget / 1000000).toFixed(1)}M</span>
          </div>
          <div className="spec-item">
            <span className="spec-label">Size</span>
            <span className="spec-value">{(formData.projectSize * 0.247).toFixed(2)} ac</span>
          </div>
          <div className="spec-item">
            <span className="spec-label">Building Type</span>
            <span className="spec-value">{formData.buildingType}</span>
          </div>
          <div className="spec-item">
            <span className="spec-label">Sustainability</span>
            <span className="spec-value">{formData.sustainability}</span>
          </div>
        </div>
      </div>
    </div>
  )
}

export default OutputCard;
