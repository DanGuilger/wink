// Every text people read lives here. The voice is in docs/brand/voice.md.

export const en = {
  "day.title": "Technology today",
  "day.read": "{stories} stories on {sites} sites, {ago}.",
  "day.read.countries": "{stories} stories from {countries} countries, {ago}.",
  "day.out.title": "Out looking for news.",
  "day.out": "{visited} of {sites} sites so far.",
  "day.telling.title": "Back with a lot to tell.",
  "day.telling": "Putting the day in my own words.",
  "day.again": "Looking for what is new: {visited} of {sites} sites.",
  "day.stillTelling":
    "For now, in the words of the sites. Mine are on the way: {told} of {topics} topics.",
  "day.noModel":
    "There is nothing on this computer for me to write with, so these are the words of the sites.",
  "day.nothing.title": "Nothing worth the flight today.",
  "day.nothing": "Good news, really. I will look again in half an hour.",
  "day.lost.title": "I could not land anywhere.",
  "day.lost": "None of the {sites} sites answered. Is this computer online?",
  "day.sendOut": "Look again",
  "day.topics": "What happened",
  "day.writing": "There is more.",
  "day.writing.one": "I am writing one more page. It lands here when it is ready.",
  "day.writing.next": "I am writing {count} more pages. Each one lands here when it is ready.",
  "day.end": "That is what mattered today.",
  "day.end.next": "You are up to date. I look again every half hour.",
  "day.silent.one": "{names} has not answered for days. I keep trying.",
  "day.silent": "These sites have not answered for days: {names}. I keep trying.",
  "day.smaller.show": "Show {count} smaller things",
  "day.smaller.hide": "Hide the smaller things",

  "topic.told.one": "Told by {source}",
  "topic.told": "Told by {count} sites",
  "topic.told.countries": "{count} sites in {countries} countries",
  "topic.open": "Tell me more",
  "topic.close": "Fold it back",
  "topic.interested": "Interests me",
  "topic.notInterested": "Not for me",
  "topic.less": "Got it, less of this.",
  "topic.undo": "Bring it back",
  "topic.sources": "Where this comes from",
  "topic.says": "{source}:",
  "topic.moreSites": "And {count} more: {names}.",

  "model.offer": "I can get what is missing: {size} GB, only once. It is free.",
  "model.get": "Get it",
  "model.again": "Try again",
  "model.stop": "Stop",
  "model.progress": "How much is here",
  "model.runtime": "Getting Ollama, which runs the model: {got} of {of} GB.",
  "model.installing": "Putting Ollama in its place.",
  "model.model": "Getting the model that writes: {got} of {of} GB.",
  "model.done": "All here. I am writing the day in my own words.",
  "model.byHand": "Install Ollama, and I get the rest:",
  "model.problem.room": "There is not enough room on the disk for it.",
  "model.problem.connection": "The connection failed. What already came is kept.",
  "model.problem.signature":
    "What came was not signed by the makers of Ollama, so I threw it away.",
  "model.problem.runtime": "Ollama did not open. It may need this computer to restart.",

  "start.offer":
    "I can open with Windows, next to the clock, and have this ready before you ask.",
  "start.yes": "Open with Windows",
  "start.no": "No, thanks",

  "theme.technology": "Technology",

  "time.now": "just now",
  "time.minutes": "{count} min ago",
  "time.hours": "{count} h ago",

  "status.asleep": "Wink's engine is not answering. Trying again in a few seconds.",
} as const;
