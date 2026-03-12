import React from 'react'
import LocationSearch from './LocationSearch'
import '../styles/components/FormCard.css'

export default function FormCard({ 
  formData, 
  isLoading, 
  onInputChange, 
  onSliderChange, 
  onSubmit,
  formatCurrency 
}) {
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && e.ctrlKey) {
      onSubmit(e)
    }
  }

  return (
    <div className="form-card">
      <div className="form-card-header">
        <h2>Project Details</h2>
      </div>
      
      <form onSubmit={onSubmit} className="form-card-content">


        <div className="form-group">
          <label>Project Name</label>
          <input
            type="text"
            name="projectName"
            className="form-input"
            placeholder="e.g., Nairobi Main Hospital"
            value={formData.projectName}
            onChange={onInputChange}
          />
        </div>

        <div className="form-group">
          <label>Project Type</label>
          <select
            name="projectType"
            className="form-input"
            value={formData.projectType}
            onChange={onInputChange}
          >
            <option value="school">School/Institution</option>
            <option value="hospital">Hospital/Healthcare</option>
            <option value="roads">Roads & Infrastructure</option>
            <option value="water">Water Systems</option>
            <option value="energy">Energy Facility</option>
            <option value="residential">Residential Complex</option>
            <option value="commercial">Commercial Center</option>
            <option value="industrial">Industrial Park</option>
            <option value="transport">Transport Hub</option>
            <option value="telecommunications">Telecommunications</option>
          </select>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Budget (KES)</label>
            <input
              type="range"
              name="budget"
              className="form-range"
              min="100000"
              max="1000000000"
              step="100000"
              value={formData.budget}
              onChange={onSliderChange}
            />
            <input
              type="number"
              name="budget"
              className="form-input"
              min="100000"
              max="1000000000"
              step="100000"
              value={formData.budget}
              onChange={onInputChange}
              style={{ marginTop: '0.5rem' }}
            />
            <span className="form-value">{formatCurrency(formData.budget)}</span>
          </div>

          <div className="form-group">
            <label>Project Size (acres)</label>
            <input
              type="range"
              name="projectSize"
              className="form-range"
              min="0.308"
              max="617"
              step="0.125"
              value={formData.projectSize}
              onChange={onSliderChange}
            />
            <input
              type="number"
              name="projectSize"
              className="form-input"
              min="0.308"
              max="617"
              step="0.125"
              value={formData.projectSize}
              onChange={onInputChange}
              style={{ marginTop: '0.5rem' }}
            />
            <span className="form-value">{Number(formData.projectSize).toFixed(2)} ac</span>
          </div>
        </div>

        <div className="form-group">
          <label>Location</label>
          <LocationSearch
            value={formData.location}
            onChange={val => onInputChange({ target: { name: 'location', value: val } })}
            onLocationChange={loc => {
              // Only update location name if present
              if (loc.name) {
                onInputChange({ target: { name: 'location', value: loc.name } })
              }
              if (loc.lat != null && loc.lon != null) {
                onInputChange({ target: { name: 'lat', value: loc.lat } })
                onInputChange({ target: { name: 'lon', value: loc.lon } })
              }
            }}
          />
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Building Type</label>
            <select
              name="buildingType"
              className="form-input"
              value={formData.buildingType}
              onChange={onInputChange}
            >
              <option value="residential">Residential</option>
              <option value="commercial">Commercial</option>
              <option value="industrial">Industrial</option>
              <option value="institutional">Institutional</option>
              <option value="mixed-use">Mixed Use</option>
            </select>
          </div>

          <div className="form-group">
            <label>Sustainability</label>
            <select
              name="sustainability"
              className="form-input"
              value={formData.sustainability}
              onChange={onInputChange}
            >
              <option value="standard">Standard</option>
              <option value="medium">Medium (Green features)</option>
              <option value="high">High (Net-zero design)</option>
            </select>
          </div>
        </div>

        <div className="form-group">
          <label>Eco Features</label>
          <select
            name="ecoFeatures"
            className="form-input"
            value={formData.ecoFeatures}
            onChange={onInputChange}
          >
            <option value="solar">Solar Energy</option>
            <option value="rainwater">Rainwater Harvesting</option>
            <option value="geothermal">Geothermal</option>
            <option value="wind">Wind Power</option>
            <option value="combined">Combined Renewable</option>
            <option value="none">None</option>
          </select>
        </div>
      </form>
    </div>
  )
}
