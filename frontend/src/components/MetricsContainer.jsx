import React from 'react'
import MetricsCard from './MetricsCard'
import CurvedArrow from './CurvedArrow'
import '../styles/components/MetricsContainer.css'

export default function MetricsContainer() {
  const metrics = [
    {
      icon: '📏',
      title: 'Elevation Profile',
      value: '1,245m MSL',
      description: 'Site elevation meets required standards for optimal development.',
      position: 'left-top'
    },
    {
      icon: '🌍',
      title: 'Bearing Capacity',
      value: '250 kPa',
      description: 'Soil can support planned structural loads safely.',
      position: 'left-bottom'
    },
    {
      icon: '💧',
      title: 'Drainage Grade',
      value: 'Moderate',
      description: 'Adequate drainage system required for site management.',
      position: 'right-top'
    },
    {
      icon: '🌱',
      title: 'Vegetation Index',
      value: 'NDVI: 0.68',
      description: 'Moderate vegetation coverage allows for strategic land use.',
      position: 'right-bottom'
    }
  ]

  const arrows = [
    { startPos: { x: 80, y: 80 }, endPos: { x: 150, y: 100 }, direction: 'right' },
    { startPos: { x: 80, y: 220 }, endPos: { x: 150, y: 200 }, direction: 'right' },
    { startPos: { x: 220, y: 100 }, endPos: { x: 150, y: 80 }, direction: 'left' },
    { startPos: { x: 220, y: 200 }, endPos: { x: 150, y: 220 }, direction: 'left' }
  ]

  return (
    <div className="metrics-container">
      {metrics.map((metric, idx) => (
        <MetricsCard
          key={idx}
          icon={metric.icon}
          title={metric.title}
          value={metric.value}
          description={metric.description}
          position={metric.position}
        />
      ))}
      
      {arrows.map((arrow, idx) => (
        <CurvedArrow
          key={idx}
          startPos={arrow.startPos}
          endPos={arrow.endPos}
          direction={arrow.direction}
        />
      ))}
    </div>
  )
}
