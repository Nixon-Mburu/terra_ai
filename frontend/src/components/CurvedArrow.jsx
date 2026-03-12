import React from 'react'
import '../styles/components/CurvedArrow.css'

export default function CurvedArrow({ startPos, endPos, direction = 'right' }) {
  const getArrowPath = () => {
    const { x: x1, y: y1 } = startPos
    const { x: x2, y: y2 } = endPos
    
    const midX = (x1 + x2) / 2
    const midY = (y1 + y2) / 2
    const curveOffset = 40
    
    return `M ${x1} ${y1} Q ${midX + curveOffset} ${midY} ${x2} ${y2}`
  }

  return (
    <svg
      className={`curved-arrow curved-arrow-${direction}`}
      viewBox="0 0 300 300"
      preserveAspectRatio="none"
    >
      <defs>
        <style>{`
          .arrow-path {
            fill: none;
            stroke: #999999;
            stroke-width: 3;
            stroke-linecap: round;
            stroke-dasharray: 5,5;
            filter: url(#pencilSketch);
          }
          .arrow-head {
            fill: #999999;
            filter: url(#pencilSketch);
          }
        `}</style>
        <filter id="pencilSketch">
          <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" result="noise" />
          <feDisplacementMap in="SourceGraphic" in2="noise" scale="2" />
        </filter>
      </defs>
      <path
        className="arrow-path"
        d={getArrowPath()}
      />
      <polygon
        className="arrow-head"
        points={`${endPos.x},${endPos.y} ${endPos.x - 8},${endPos.y - 6} ${endPos.x - 8},${endPos.y + 6}`}
      />
    </svg>
  )
}
