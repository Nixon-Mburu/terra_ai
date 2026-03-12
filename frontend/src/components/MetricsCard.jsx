import React from 'react'
import '../styles/components/MetricsCard.css'

export default function MetricsCard({ icon, title, value, description, position }) {
  return (
    <div className={`metrics-card metrics-card-${position}`}>
      <div className="metrics-card-icon">{icon}</div>
      <div className="metrics-card-content">
        <h3 className="metrics-card-title">{title}</h3>
        <p className="metrics-card-value">{value}</p>
        {description && <p className="metrics-card-description">{description}</p>}
      </div>
    </div>
  )
}
