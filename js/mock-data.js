/* ==========================================================================
   Clearing — mock-data.js

   This file is the ONLY place that should know what fake data looks like.
   api.js reads/writes through here while there is no real backend. Once a
   backend exists, this file (and the mock branch inside api.js) can be
   deleted without touching any page-level JS — every page only ever talks
   to the functions in api.js.
   ========================================================================== */

const MockData = (() => {

  function seedIfEmpty() {
    if (Utils.storageGet("seeded")) return;

    const today = Utils.isoDate();

    const user = {
      id: "u_1",
      name: "Vaishnavi",
      email: "vaishnavi@example.com",
      avatarInitials: "V",
      theme: "dark",
      notifications: { dailyCheckIn: true, weeklySummary: true },
      createdAt: Utils.daysAgo(42),
    };

    const conversations = [
      {
        id: "c_1",
        title: "Feeling overwhelmed with exams",
        updatedAt: Utils.daysAgo(0),
        messages: [
          { id: "m_1", role: "user", text: "I feel overwhelmed with exams coming up.", createdAt: Utils.daysAgo(0) },
          { id: "m_2", role: "ai", text: "That sounds like a lot to carry right now. Do you want to talk through what's feeling heaviest — the amount of material, the timing, or something else?", createdAt: Utils.daysAgo(0) },
          { id: "m_3", role: "user", text: "Mostly that there isn't enough time.", createdAt: Utils.daysAgo(0) },
          { id: "m_4", role: "ai", text: "That's a real pressure. Sometimes breaking things into smaller, scheduled pieces makes the total feel less overwhelming, even if the amount of work doesn't change. Would it help to think through a rough plan together?", createdAt: Utils.daysAgo(0) },
        ],
      },
      {
        id: "c_2",
        title: "A difficult conversation with a friend",
        updatedAt: Utils.daysAgo(2),
        messages: [
          { id: "m_5", role: "user", text: "I had a difficult day, a friend and I argued.", createdAt: Utils.daysAgo(2) },
          { id: "m_6", role: "ai", text: "I'm sorry that happened — arguments with people we're close to can sit with us for a while. What's on your mind about it right now?", createdAt: Utils.daysAgo(2) },
        ],
      },
      {
        id: "c_3",
        title: "Trying to name what I'm feeling",
        updatedAt: Utils.daysAgo(5),
        messages: [
          { id: "m_7", role: "user", text: "I don't know what I'm feeling today, just off.", createdAt: Utils.daysAgo(5) },
          { id: "m_8", role: "ai", text: "That's okay — sometimes 'off' is exactly the right word until we sit with it a bit longer. Has anything changed recently, even something small?", createdAt: Utils.daysAgo(5) },
        ],
      },
    ];

    const moodIds = ["great", "good", "okay", "good", "low", "okay", "great", "good", "verylow", "okay", "good", "great"];
    const moods = moodIds.map((moodId, i) => ({
      id: Utils.uid("mood"),
      date: Utils.daysAgo(moodIds.length - 1 - i),
      moodId,
      note: i === 4 ? "Rough day, didn't sleep well." : "",
    }));

    const journalEntries = [
      {
        id: "j_1",
        date: Utils.daysAgo(0),
        moodId: "good",
        title: "",
        body: "Today felt steadier than most. I got through my to-do list without rushing and took an actual break at lunch instead of scrolling through my phone. Small thing, but it mattered.",
      },
      {
        id: "j_2",
        date: Utils.daysAgo(3),
        moodId: "low",
        title: "",
        body: "Hard to focus today. Kept thinking about the deadline and comparing my progress to everyone else's. I know that's not a fair way to measure it, but it's hard to shake off in the moment.",
      },
      {
        id: "j_3",
        date: Utils.daysAgo(7),
        moodId: "great",
        title: "",
        body: "Genuinely good day. Went for a walk in the evening and the weather was perfect. Talked to my sister for an hour, first proper conversation in weeks.",
      },
    ];

    const activityLibrary = [
      "Drink water",
      "Take a short walk",
      "Journal for 5 minutes",
      "Get some fresh air",
      "Listen to music",
      "Practice breathing",
      "Talk to someone you trust",
      "Take a screen break",
    ];
    const activities = [
      { id: Utils.uid("act"), label: "Drink water", date: today, completed: true, recurring: true },
      { id: Utils.uid("act"), label: "Take a short walk", date: today, completed: false, recurring: true },
      { id: Utils.uid("act"), label: "Journal for 5 minutes", date: today, completed: false, recurring: false },
      { id: Utils.uid("act"), label: "Practice breathing", date: today, completed: false, recurring: true },
    ];

    Utils.storageSet("user", user);
    Utils.storageSet("conversations", conversations);
    Utils.storageSet("moods", moods);
    Utils.storageSet("journalEntries", []);
    Utils.storageSet("activities", activities);
    Utils.storageSet("activityLibrary", activityLibrary);
    Utils.storageSet("session", null);
    Utils.storageSet("seeded", true);
  }

  /* A small bank of gentle, clearly-non-clinical canned AI replies used only
     for the mock chat experience, keyed loosely by simple keyword matching.
     A real backend response would replace `generateAiReply` entirely. */
  function generateAiReply(userText) {
    const text = userText.toLowerCase();
    const replies = {
      anxious: "It makes sense to feel anxious, especially when a lot feels uncertain. What does the anxiety feel like right now — racing thoughts, a physical tightness, something else?",
      overwhelmed: "That's a lot to hold at once. If it's alright, let's slow down — what feels like the most pressing piece of it?",
      sad: "I'm glad you're putting words to it. Sadness like that usually has a reason behind it, even if it's not obvious right away. Do you want to talk about what led up to it?",
      lonely: "Feeling lonely is hard, even when people are around. Has that feeling been building for a while, or did something specific bring it up today?",
      angry: "That sounds frustrating. Sometimes anger is pointing at something underneath it — do you know what that might be for you right now?",
      tired: "Being tired in more than just a physical way can wear on you. Is it more your body or your mind that feels worn out?",
      default: "Thank you for sharing that with me. Can you tell me a little more about what's been on your mind?",
    };
    const match = Object.keys(replies).find((key) => key !== "default" && text.includes(key));
    return replies[match || "default"];
  }

  return { seedIfEmpty, generateAiReply, activityLibrary: () => Utils.storageGet("activityLibrary", []) };
})();
