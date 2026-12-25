/** Post topics are stored as a leading tag in the post body ("#question …"). */
export type PostTopic = { id: string; label: string; hint: string; template: string };

export const POST_TOPICS: PostTopic[] = [
  {
    id: "idea",
    label: "Idea",
    hint: "A setup or level you are watching",
    template: "Instrument: XAUUSD\nTimeframe: \nLevel I'm watching: \nWhy: \nWhat would prove me wrong: ",
  },
  {
    id: "question",
    label: "Question",
    hint: "Ask the community for help",
    template: "My question: \n\nWhat I already tried: ",
  },
  {
    id: "analysis",
    label: "Analysis",
    hint: "Your read of the market",
    template: "Bias: \nKey levels: \nNews to watch: \nScenarios: ",
  },
  {
    id: "trade-review",
    label: "Trade review",
    hint: "What happened in a trade and what you learned",
    template: "Entry: \nStop loss: \nTake profit: \nRisk: % of account\nResult: \nWhat I did well: \nWhat I'll do differently: ",
  },
  {
    id: "lesson",
    label: "Lesson",
    hint: "Something that changed how you trade",
    template: "",
  },
];

const IDS = new Set(POST_TOPICS.map((t) => t.id));

export function topicLabel(id: string): string {
  return POST_TOPICS.find((t) => t.id === id)?.label ?? id;
}

export function withTopic(topic: string | null, body: string): string {
  const text = body.trim();
  return topic && IDS.has(topic) ? `#${topic} ${text}` : text;
}

export function splitTopic(body: string): { topic: string | null; text: string } {
  const m = /^#([a-z-]+)\s+/.exec(body);
  if (m && IDS.has(m[1])) return { topic: m[1], text: body.slice(m[0].length) };
  return { topic: null, text: body };
}
