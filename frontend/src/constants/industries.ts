const KEYWORDS: Record<string, string[]> = {
  'SaaS': ['saas', 'software', 'subscription', 'cloud', 'b2b', 'platform', 'service'],
  'Marketplace': ['marketplace', 'peer-to-peer', 'two-sided', 'connects', 'buyers', 'sellers', 'exchange'],
  'Consumer App': ['consumer', 'b2c', 'mobile', 'app', 'personal', 'tracker', 'habit', 'lifestyle'],
  'FinTech': ['fintech', 'finance', 'banking', 'payment', 'investing', 'trading', 'loan', 'credit', 'money', 'wallet', 'budgeting', 'financial'],
  'HealthTech': ['health', 'medical', 'fitness', 'wellness', 'patient', 'doctor', 'clinic', 'hospital', 'telehealth', 'therapy'],
  'EdTech': ['education', 'learning', 'students', 'school', 'tutor', 'course', 'university', 'teacher', 'academy'],
  'AI / ML': ['ai', 'machine learning', 'artificial intelligence', 'llm', 'generative', 'neural', 'nlp', 'gpt', 'bot'],
  'E-commerce': ['e-commerce', 'ecommerce', 'retail', 'store', 'shop', 'cart', 'checkout', 'dtc', 'd2c', 'goods'],
  'Social Network': ['social', 'community', 'friends', 'creators', 'chat', 'messaging', 'dating'],
  'Developer Tools': ['developer', 'developers', 'devtool', 'api', 'sdk', 'ide', 'git', 'coding', 'code', 'engineers'],
  'Climate Tech': ['climate', 'sustainability', 'carbon', 'renewable', 'energy', 'environment'],
  'Enterprise Software': ['enterprise', 'corporate', 'erp', 'crm', 'hr', 'management'],
  'Gaming': ['game', 'gaming', 'esports', 'players', 'console', 'gamers', 'multiplayer'],
  'Media & Entertainment': ['media', 'entertainment', 'content', 'video', 'music', 'streaming', 'podcast', 'movies'],
  'BioTech': ['biotech', 'biology', 'genetics', 'pharma', 'drug', 'therapeutics', 'clinical'],
  'Hardware': ['hardware', 'device', 'electronics', 'iot', 'wearable', 'manufacturing', 'equipment'],
  'Robotics': ['robot', 'robotics', 'automation', 'drone', 'autonomous'],
  'SpaceTech': ['space', 'satellite', 'rocket', 'aerospace', 'orbit'],
  'Web3 / Crypto': ['web3', 'crypto', 'blockchain', 'nft', 'defi', 'token', 'decentralized'],
  'Cybersecurity': ['security', 'cybersecurity', 'hacker', 'threat', 'firewall', 'encryption', 'privacy'],
  'Logistics': ['logistics', 'supply chain', 'delivery', 'shipping', 'freight', 'warehouse', 'transport'],
  'PropTech': ['real estate', 'proptech', 'property', 'housing', 'tenant', 'landlord', 'rent', 'lease'],
};

export const INDUSTRIES = [...Object.keys(KEYWORDS), 'Other'];

const escapeRegExp = (text: string) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** Up to three industries ranked by keyword hits, used while the AI classifier is thinking. */
export function guessIndustries(description: string): string[] {
  return Object.entries(KEYWORDS)
    .map(([industry, words]) => ({
      industry,
      hits: words.filter((word) => new RegExp(`\\b${escapeRegExp(word)}\\b`, 'i').test(description)).length,
    }))
    .filter((entry) => entry.hits > 0)
    .sort((a, b) => b.hits - a.hits)
    .slice(0, 3)
    .map((entry) => entry.industry);
}

export const matchIndustry = (value: string) =>
  INDUSTRIES.find((industry) => industry.toLowerCase() === value.toLowerCase()) ?? '';
