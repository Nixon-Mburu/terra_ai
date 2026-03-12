/**
 * Prepares form data for LLM processing
 * Structures the form data into a prompt for infrastructure generation
 */
export const prepareFormForLLM = (formData) => {
  return {
    projectIdea: formData.projectIdea || '',
    projectName: formData.projectName || '',
    projectType: formData.projectType,
    budget: formData.budget,
    projectSize: formData.projectSize,
    sustainability: formData.sustainability,
    location: formData.location || '',
    buildingType: formData.buildingType,
    ecoFeatures: formData.ecoFeatures,
  }
}

/**
 * Creates a detailed prompt for the LLM based on form data
 */
export const createInfrastructurePrompt = (formData) => {
  const prepared = prepareFormForLLM(formData)
  
  return `You are an expert infrastructure planning AI. Based on the following project specifications, generate a comprehensive infrastructure design plan in JSON format.

Project Details:
- Project Idea: ${prepared.projectIdea}
- Project Name: ${prepared.projectName}
- Project Type: ${prepared.projectType}
- Location: ${prepared.location}
- Building Type: ${prepared.buildingType}
- Budget (KES): ${prepared.budget}
- Project Size: ${prepared.projectSize} hectares
- Sustainability Level: ${prepared.sustainability}
- Eco Features: ${prepared.ecoFeatures}

Generate a detailed infrastructure design plan as a JSON object with the following structure:
{
  "design": {
    "infrastructureType": "string",
    "estimatedCost": number,
    "timeline": "string",
    "materials": [
      {
        "name": "string",
        "quantity": "string",
        "supplier": "string",
        "unitCost": number
      }
    ],
    "sustainability": {
      "score": number,
      "carbonFootprint": number,
      "energyEfficiency": "string",
      "renewableSources": ["string"]
    },
    "environmental": {
      "terrain": "string",
      "elevation": string,
      "nearbyFeatures": "string",
      "environmentalImpact": "string"
    },
    "designParameters": {
      "primaryMaterial": "string",
      "detailLevel": "string",
      "scaleMultiplier": number
    },
    "feasibility": {
      "score": number,
      "recommendations": ["string"],
      "roi": "string",
      "communityBenefit": "string"
    }
  }
}

Respond ONLY with the JSON object, no additional text.`
}
