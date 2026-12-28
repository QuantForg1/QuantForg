/** Course cover photos (QuantForg Cloudinary, AI-generated). An uploaded cover wins. */
const BASE = "https://res.cloudinary.com/emzotavx/image/upload/f_auto,q_auto,c_fill,w_800,h_450";

export const COVER_PHOTOS: Record<string, string> = {
  "forex-fundamentals": `${BASE}/v1798450195/quantforg/academy/forex-fundamentals/what-is-forex-hero.jpg`,
  "platforms-and-brokers": `${BASE}/v1798450232/quantforg/academy/platforms-and-brokers/broker-role-hero.jpg`,
  "risk-management": `${BASE}/v1798450254/quantforg/academy/risk-management/maths-of-losses-hero.jpg`,
  "technical-analysis": `${BASE}/v1798450258/quantforg/academy/technical-analysis/support-resistance-hero.jpg`,
  "candlesticks-price-action": `${BASE}/v1798450261/quantforg/academy/candlesticks-price-action/candle-story-hero.jpg`,
  "fundamental-analysis": `${BASE}/v1798450264/quantforg/academy/fundamental-analysis/central-banks-hero.jpg`,
  "trading-strategies": `${BASE}/v1798450269/quantforg/academy/trading-strategies/trading-styles-hero.jpg`,
  "institutional-concepts": `${BASE}/v1798450328/quantforg/academy/institutional-concepts/liquidity-pools-hero.jpg`,
  "trading-psychology": `${BASE}/v1798450275/quantforg/academy/trading-psychology/fear-greed-hero.jpg`,
  "systems-backtesting": `${BASE}/v1798450325/quantforg/academy/systems-backtesting/writing-rules-hero.jpg`,
  "gold-trading-masterclass": `${BASE}/v1798450285/quantforg/academy/gold-trading-masterclass/what-moves-gold-hero.jpg`,
  "algorithmic-trading": `${BASE}/v1798450288/quantforg/academy/algorithmic-trading/how-bots-work-hero.jpg`,
  "prop-and-professional": `${BASE}/v1798450292/quantforg/academy/prop-and-professional/prop-rules-hero.jpg`,
};
