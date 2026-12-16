# Game sessions and replay notes

## A reserved game

1. A game library calls `prepare_game_session` with its reservation (`origin`, `session_key`), the game and a format. The format can be an id (`gen9ou`) or words (`OU`, `dobles`, `tiempo real`); an unknown one uses the format set in Settings.
2. The answer is the battle's address, `hoard://silver/battle/{id}`. The battle waits as *Ready to play*, on the home page and at that address, with the planned time.
3. Sending the same reservation again updates that battle: a new time, another format, or `state: "cancelled"` to set it aside until it is planned again.
4. **Play now** starts it with the trainer played last against a saved one. **Choose teams and rules** opens the battle form for it (`battle_start` with `battle_id`).
5. When it ends, the app logs the session in the library (start, minutes, reservation) and attaches the replay. If the time was already logged from the reservation, the replay joins that session. The panel of the battle opens the session, corrects the minutes, sends it again if the library was not running, and adds another battle to the same session.

The same `request_id` always gets the same answer; `family_delivery_get` returns it after a lost reply.

## Turns

`battle_turns` lists every turn with its moves, knockouts and address. A battle's address opens at a turn with the locator `turn:{n}`, and a real-time replay at a moment with `tick:{n}` (30 per second). A session receives every turn; the noted ones and the knockouts carry a label.

## Notebook

`replay_mark_save` notes a moment of a finished battle, `replay_marks` searches them and `replay_mark_remove` takes one out. Each note has its address, `hoard://silver/moment/{id}`. The titles label the turns of the session the battle belongs to.

## Tools

| Tool | Use |
| --- | --- |
| `prepare_game_session`, `family_delivery_get` | Receive a reservation and recover its answer |
| `game_sessions_list`, `game_session_play`, `game_session_save` | See the reserved games, start one, send it back or correct its minutes |
| `game_sessions_recent`, `battle_attach_session` | Join a finished battle to a logged session |
| `battle_turns` | The address of every turn |
| `replay_mark_save`, `replay_marks`, `replay_mark_get`, `replay_mark_remove` | The notebook |
