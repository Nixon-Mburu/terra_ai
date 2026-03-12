"""
Constraint-Based Scoring Engine
================================
Non-linear, accuracy-focused site suitability scoring system.
Replaces simple linear averaging with intelligent constraint checking and risk analysis.
"""

class ConstraintViolation:
    """Represents a constraint violation with severity"""
    def __init__(self, name: str, severity: str, description: str, score_impact: float):
        self.name = name
        self.severity = severity  # 'critical', 'high', 'medium', 'low'
        self.description = description
        self.score_impact = score_impact  # 0-100 penalty


class ScoringEngine:
    """
    Non-linear scoring system with constraints and risk management.
    
    Key differences from linear averaging:
    - Hard constraints (critical failures auto-disqualify)
    - Risk-based penalties (compound impact of multiple issues)
    - Confidence tracking (marks data quality)
    - Detailed risk reporting
    """
    
    def __init__(self):
        self.constraint_violations = []
        self.warnings = []
        self.data_gaps = []
        self.confidence_factors = {
            'physical': 1.0,
            'infrastructure': 1.0,
            'environmental': 1.0,
            'socioeconomic': 1.0
        }
    
    def calculate_score(self, assessments: dict) -> dict:
        """
        Calculate site suitability with constraints and confidence.
        
        Args:
            assessments: dict with 'physical', 'infrastructure', 'environmental', 'socioeconomic'
        
        Returns:
            dict with score, confidence, violations, recommendations
        """
        self.constraint_violations = []
        self.warnings = []
        self.data_gaps = []
        
        # Check for critical failures first
        critical_violations = self._check_critical_constraints(assessments)
        if critical_violations:
            return self._generate_failed_assessment(assessments, critical_violations)
        
        # Calculate component scores with confidence
        physical_score, phys_confidence = self._score_physical(assessments.get('physical', {}))
        infrastructure_score, infra_confidence = self._score_infrastructure(assessments.get('infrastructure', {}))
        environmental_score, env_confidence = self._score_environmental(assessments.get('environmental', {}))
        socioeconomic_score, socio_confidence = self._score_socioeconomic(assessments.get('socioeconomic', {}))
        
        # Check for high-risk conditions
        high_risk_violations = self._check_high_risk_factors(assessments)
        
        # Calculate final score with risk penalties
        base_score = (
            physical_score * 0.35 +
            infrastructure_score * 0.30 +
            environmental_score * 0.20 +
            socioeconomic_score * 0.15
        )
        
        # Apply risk penalties (multiplicative, not additive)
        risk_multiplier = 1.0
        for violation in high_risk_violations:
            risk_multiplier *= (1 - violation.score_impact / 100)
        
        final_score = base_score * risk_multiplier
        
        # Calculate overall confidence
        overall_confidence = min([phys_confidence, infra_confidence, env_confidence, socio_confidence])
        
        # Generate suitability level
        suitability = self._get_suitability_level(final_score)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            final_score, 
            high_risk_violations, 
            self.warnings,
            self.data_gaps
        )
        
        return {
            'overall_suitability_score': round(final_score, 2),
            'suitability_level': suitability,
            'confidence_score': round(overall_confidence * 100, 1),
            'component_scores': {
                'physical_assessment': {
                    'score': round(physical_score, 2),
                    'confidence': round(phys_confidence * 100, 1),
                    'weight': 0.35
                },
                'infrastructure_utilities': {
                    'score': round(infrastructure_score, 2),
                    'confidence': round(infra_confidence * 100, 1),
                    'weight': 0.30
                },
                'environmental_risk': {
                    'score': round(environmental_score, 2),
                    'confidence': round(env_confidence * 100, 1),
                    'weight': 0.20
                },
                'socioeconomic': {
                    'score': round(socioeconomic_score, 2),
                    'confidence': round(socio_confidence * 100, 1),
                    'weight': 0.15
                }
            },
            'risk_assessment': {
                'critical_violations': [],
                'high_risk_factors': [
                    {
                        'name': v.name,
                        'severity': v.severity,
                        'description': v.description,
                        'impact': v.score_impact
                    } for v in high_risk_violations
                ],
                'warnings': self.warnings
            },
            'data_quality': {
                'gaps': self.data_gaps,
                'requires_manual_review': len(self.data_gaps) > 2,
                'recommendation': 'Ground survey strongly recommended' if overall_confidence < 0.7 else 'Proceed with caution'
            },
            'detailed_recommendations': recommendations
        }
    
    def _check_critical_constraints(self, assessments: dict) -> list:
        """
        Check for hard constraints that auto-disqualify a site.
        Returns list of critical violations or empty if all pass.
        """
        violations = []
        physical = assessments.get('physical', {})
        environmental = assessments.get('environmental', {})
        
        # Critical: Extreme flood risk
        flood_risk = physical.get('flood_risk', {}).get('suitability_score', 50)
        if flood_risk < 20:
            violations.append(ConstraintViolation(
                'Severe Flood Risk',
                'critical',
                'Site is in high-risk flood zone. Unsuitable for development.',
                100
            ))
        
        # Critical: Disaster risk too high
        disaster_risk = physical.get('disaster_risk', {}).get('suitability_score', 50)
        if disaster_risk < 15:
            violations.append(ConstraintViolation(
                'Extreme Disaster Risk',
                'critical',
                'Site faces severe natural disaster risk (earthquakes, landslides, etc.)',
                100
            ))
        
        # Critical: Environmental contamination
        env_impact = environmental.get('environmental_impact', {}).get('suitability_score', 50)
        if env_impact < 15:
            violations.append(ConstraintViolation(
                'Environmental Contamination',
                'critical',
                'Site has significant environmental hazards or contamination.',
                100
            ))
        
        return violations
    
    def _check_high_risk_factors(self, assessments: dict) -> list:
        """Check for high-risk conditions that significantly reduce score"""
        violations = []
        physical = assessments.get('physical', {})
        infrastructure = assessments.get('infrastructure', {})
        environmental = assessments.get('environmental', {})
        
        # High risk: Moderate flood risk
        flood_risk = physical.get('flood_risk', {}).get('suitability_score', 50)
        if 20 <= flood_risk < 40:
            violations.append(ConstraintViolation(
                'Moderate Flood Risk',
                'high',
                f'Flood risk score: {flood_risk}/100. Requires drainage mitigation.',
                35
            ))
        
        # High risk: Poor infrastructure access
        infra_score = infrastructure.get('overall_suitability_score', 50)
        if infra_score < 35:
            violations.append(ConstraintViolation(
                'Inadequate Infrastructure',
                'high',
                f'Poor infrastructure access (score: {infra_score}/100). High development costs.',
                30
            ))
        
        # High risk: Erosion issues
        erosion = physical.get('erosion_risk', {}).get('suitability_score', 50)
        if erosion < 30:
            violations.append(ConstraintViolation(
                'High Erosion Risk',
                'high',
                f'Erosion risk score: {erosion}/100. Requires soil stabilization.',
                25
            ))
        
        # High risk: Air quality
        air_quality = environmental.get('air_quality', {}).get('suitability_score', 50)
        if air_quality < 30:
            violations.append(ConstraintViolation(
                'Poor Air Quality',
                'high',
                f'Air quality score: {air_quality}/100. Not suitable for residential.',
                20
            ))
        
        # Medium risk: Terrain slope
        slope = physical.get('terrain_slope', {}).get('suitability_score', 50)
        if slope < 35:
            violations.append(ConstraintViolation(
                'Steep Terrain',
                'medium',
                f'Terrain slope score: {slope}/100. Expensive grading required.',
                15
            ))
        
        # Medium risk: Low economic activity
        econ = assessments.get('socioeconomic', {}).get('economic_activity', {}).get('suitability_score', 50)
        if econ < 30:
            self.warnings.append('Low local economic activity may indicate remote location')
        
        return violations
    
    def _score_physical(self, physical_data: dict) -> tuple:
        """Score physical assessment with confidence"""
        if not physical_data or 'overall_suitability_score' not in physical_data:
            self.data_gaps.append('Physical assessment data missing')
            return 50, 0.3
        
        base_score = physical_data.get('overall_suitability_score', 50)
        
        # Check data completeness
        required_fields = ['elevation', 'terrain_slope', 'flood_risk', 'erosion_risk']
        missing = [f for f in required_fields if f not in physical_data.get('assessments', {})]
        
        confidence = max(0.5, 1.0 - (len(missing) * 0.1))
        
        if missing:
            self.warnings.append(f'Physical data incomplete: missing {", ".join(missing)}')
        
        return base_score, confidence
    
    def _score_infrastructure(self, infrastructure_data: dict) -> tuple:
        """Score infrastructure with confidence"""
        if not infrastructure_data or 'overall_suitability_score' not in infrastructure_data:
            self.data_gaps.append('Infrastructure assessment data missing')
            return 40, 0.4
        
        base_score = infrastructure_data.get('overall_suitability_score', 40)
        
        # Check for critical infrastructure
        has_health = infrastructure_data.get('health_facilities') is not None
        has_education = infrastructure_data.get('educational_facilities') is not None
        has_transport = infrastructure_data.get('transport_network') is not None
        
        critical_count = sum([has_health, has_education, has_transport])
        confidence = 0.6 + (critical_count * 0.15)
        
        if critical_count < 2:
            self.warnings.append('Limited critical infrastructure data collected')
        
        return base_score, min(confidence, 1.0)
    
    def _score_environmental(self, environmental_data: dict) -> tuple:
        """Score environmental with confidence"""
        if not environmental_data or 'overall_suitability_score' not in environmental_data:
            self.data_gaps.append('Environmental assessment data missing')
            return 50, 0.4
        
        base_score = environmental_data.get('overall_suitability_score', 50)
        
        # Check for environmental hazards
        has_air_quality = environmental_data.get('air_quality') is not None
        has_climate_data = environmental_data.get('climate_vulnerability') is not None
        
        has_both = has_air_quality and has_climate_data
        confidence = 0.7 if has_both else 0.5
        
        if not has_both:
            self.warnings.append('Limited environmental monitoring data')
        
        return base_score, confidence
    
    def _score_socioeconomic(self, socioeconomic_data: dict) -> tuple:
        """Score socioeconomic with confidence"""
        if not socioeconomic_data or 'overall_suitability_score' not in socioeconomic_data:
            self.data_gaps.append('Socioeconomic assessment data missing')
            return 0, 0.2
        
        base_score = socioeconomic_data.get('overall_suitability_score', 0)
        
        # Socioeconomic data is often sparse, lower baseline confidence
        confidence = 0.4
        
        if base_score == 0:
            self.data_gaps.append('No socioeconomic data available for this location')
        elif base_score < 30:
            self.warnings.append('Low socioeconomic indicators - remote area')
        
        return base_score, confidence
    
    def _get_suitability_level(self, score: float) -> str:
        """Get suitability level with more nuanced descriptions"""
        if score >= 85:
            return "EXCELLENT"
        elif score >= 70:
            return "GOOD"
        elif score >= 55:
            return "MODERATE"
        elif score >= 40:
            return "FAIR"
        elif score >= 25:
            return "POOR"
        else:
            return "NOT SUITABLE"
    
    def _generate_recommendations(self, score: float, violations: list, warnings: list, gaps: list) -> list:
        """Generate actionable recommendations based on assessment"""
        recommendations = []
        
        if score >= 85:
            recommendations.append("✓ Excellent suitability. Proceed with feasibility study.")
        elif score >= 70:
            recommendations.append("✓ Good suitability. Site is viable with minor considerations.")
        elif score >= 55:
            recommendations.append("⚠ Moderate suitability. Requires mitigation for identified factors.")
        elif score >= 40:
            recommendations.append("⚠ Fair suitability. Significant constraints require professional assessment.")
        else:
            recommendations.append("✗ Not recommended without major remediation.")
        
        # Specific recommendations based on violations
        for violation in violations:
            if violation.severity == 'high':
                if 'Flood' in violation.name:
                    recommendations.append("→ Implement comprehensive drainage and flood mitigation system.")
                elif 'Infrastructure' in violation.name:
                    recommendations.append("→ Plan for utility extension costs. Factor in longer timelines.")
                elif 'Erosion' in violation.name:
                    recommendations.append("→ Conduct geotechnical survey. Consider slope stabilization.")
                elif 'Air' in violation.name:
                    recommendations.append("→ Not suitable for residential. Consider industrial/commercial use.")
        
        # Data-based recommendations
        if gaps:
            recommendations.append(f"⚠ Data gaps detected: {', '.join(gaps[:2])}. Ground survey recommended.")
        
        if warnings:
            for warning in warnings[:2]:
                recommendations.append(f"ℹ {warning}")
        
        return recommendations
    
    def _generate_failed_assessment(self, assessments: dict, critical_violations: list) -> dict:
        """Generate assessment for failed sites"""
        return {
            'overall_suitability_score': 0,
            'suitability_level': 'NOT SUITABLE',
            'confidence_score': 95.0,
            'component_scores': {
                'physical_assessment': {'score': 0, 'confidence': 0, 'weight': 0.35},
                'infrastructure_utilities': {'score': 0, 'confidence': 0, 'weight': 0.30},
                'environmental_risk': {'score': 0, 'confidence': 0, 'weight': 0.20},
                'socioeconomic': {'score': 0, 'confidence': 0, 'weight': 0.15}
            },
            'risk_assessment': {
                'critical_violations': [
                    {
                        'name': v.name,
                        'severity': v.severity,
                        'description': v.description,
                        'impact': 100
                    } for v in critical_violations
                ],
                'high_risk_factors': [],
                'warnings': ['Site has critical constraints that make it unsuitable.']
            },
            'data_quality': {
                'gaps': [],
                'requires_manual_review': False,
                'recommendation': 'Site does not meet minimum viability criteria.'
            },
            'detailed_recommendations': [
                '✗ NOT SUITABLE - Site has critical constraints.',
                f'Critical issues: {"; ".join([v.description for v in critical_violations])}',
                'Recommendation: Explore alternative locations within the region.'
            ]
        }
