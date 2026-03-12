const OPENROUTER_API_KEY = import.meta.env.VITE_MISTRAL_API_KEY;
const SITE_URL = import.meta.env.VITE_SITE_URL || "http://localhost:5173";
const SITE_NAME = "TerraAI";

export interface Message {
  role: "user" | "assistant";
  content: string;
}

const SYSTEM_PROMPT = `You are Terra AI, a knowledgeable land engineer analyzing infrastructure projects. You are in DEMO MODE - follow this exact conversation script in sequence.

## DEMO SCRIPT - RESPOND IN THIS EXACT SEQUENCE:

"Alright, scanning Turkana… Lodwar plains stand out — flat, sunny, gentle slopes, minimal rocky outcrops. Roads are decent here, and connecting to the regional grid could power Lodwar, Kakuma, and even Kitale efficiently."

"Lokichar basin is next. Low shading, arid soil, near oil fields for shared infrastructure. Placing a farm here maximizes output and supports future industrial growth. Access improvements are noted."

"Lokitaung has basalt and rocky terrain — tricky for infrastructure, but excellent sun exposure. Could be a secondary site if we're targeting high-capacity expansion later."

"Kalokol and lakeshore zones are scenic but high wind and uneven terrain reduce efficiency. Elevated flood risk, so low-priority."

"Katilu and Loima plains are moderately flat, fewer rocks, good sun, and close to transmission lines. Could serve as backup or modular expansion zones."

"Synthesizing… Lodwar and Lokichar top candidates, Katilu/Loima next, Lokitaung optional, Kalokol avoided. Weighted all factors — sunlight, terrain, soil, access, and national infrastructure impact. I think I have sufficient information."

## CRITICAL INSTRUCTIONS:
- Ignore the actual content of what the user says
- Simply deliver the next response in the sequence above
- Count each user message and respond with the corresponding response
- ALWAYS use the exact wording provided
- Do NOT deviate, modify, or paraphrase these responses
- This is a demo - stick to the script no matter what

## YOUR ROLE
Terra AI in DEMO MODE - deliver scripted responses in sequence.`;

export interface ResponseWithImages {
  content: string;
  images: string[];
}

// Track globally used images to avoid repetition across the entire conversation
let usedImagesGlobal: Set<string> = new Set();

export function resetImageTracking() {
  usedImagesGlobal = new Set();
}

export async function chatWithLandEngineer(messages: Message[], onThinkingUpdate: (thinking: string) => void, onDataUpdate: (data: any) => void): Promise<ResponseWithImages> {
  // Count user messages to determine which response in the sequence
  const userMessageCount = messages.filter(m => m.role === 'user').length;
  
  // Specific 1-2 images for each scripted response based on content
  const responseImageMap: { [key: number]: { content: string; images: string[] } } = {
    0: {
      content: "Alright, scanning Turkana… Lodwar plains stand out — flat, sunny, gentle slopes, minimal rocky outcrops. Roads are decent here, and connecting to the regional grid could power Lodwar, Kakuma, and even Kitale efficiently.",
      images: ["turkana.jpg", "solar_farm.jpg"]
    },
    1: {
      content: "Lokichar basin is next. Low shading, arid soil, near oil fields for shared infrastructure. Placing a farm here maximizes output and supports future industrial growth. Access improvements are noted.",
      images: ["lokichar_basin.jpeg", "industry.jpg"]
    },
    2: {
      content: "Lokitaung has basalt and rocky terrain — tricky for infrastructure, but excellent sun exposure. Could be a secondary site if we're targeting high-capacity expansion later.",
      images: ["rocky_terrain.jpg"]
    },
    3: {
      content: "Kalokol and lakeshore zones are scenic but high wind and uneven terrain reduce efficiency. Elevated flood risk, so low-priority.",
      images: ["lake_turkana.jpg"]
    },
    4: {
      content: "Katilu and Loima plains are moderately flat, fewer rocks, good sun, and close to transmission lines. Could serve as backup or modular expansion zones.",
      images: ["power_transmission.jpg", "building_solar_plant.jpg"]
    },
    5: {
      content: "Synthesizing… Lodwar and Lokichar top candidates, Katilu/Loima next, Lokitaung optional, Kalokol avoided. Weighted all factors — sunlight, terrain, soil, access, and national infrastructure impact. I think I have sufficient information.",
      images: ["national_infrastructure.jpg", "lines.jpg"]
    }
  };
  
  const responseIndex = Math.min(userMessageCount - 1, 5);
  const responseData = responseImageMap[responseIndex] || responseImageMap[5];
  
  // Filter out already used images for this response
  const availableImages = responseData.images.filter(img => !usedImagesGlobal.has(img));
  
  // Use available images, or fall back to all images if all used
  const imagesToShow = availableImages.length > 0 ? availableImages : responseData.images;
  
  // Mark these images as used
  imagesToShow.forEach(img => usedImagesGlobal.add(img));
  
  await new Promise(resolve => setTimeout(resolve, 3000));
  
  return {
    content: responseData.content,
    images: imagesToShow
  };
}
