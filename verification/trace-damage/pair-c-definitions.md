# Pair-C fixture definitions

All eight recordings contain consistent placeholders for personal names and service URLs. Definition pointers for those replaced values are omitted. The remaining fixture definitions below do not establish the complete recorder.

The common fixture prefix in the saved tests/watch.rs is byte-identical to the public base. The custom pair-C recorder is not present at that base; the supplied masked recorder patch reproduces its checker input, without proving the exact historical recorder version. The table pins definitions, not the complete recorder.

| Recording | JSON pointer | Category | Definition file and lines | Full Fridica commit |
|---|---|---|---|---|
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/0/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/1/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_generation.json | `/effects/replay_events/2/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/0/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/1/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/2/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/3/payload/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/effects/replay_events/3/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/snapshot/alerted/0/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_no_sequence.json | `/snapshot/asks/0` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/0/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/1/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_orig.json | `/effects/replay_events/2/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/0/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/1/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/2/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/3/payload/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/effects/replay_events/3/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/snapshot/alerted/0/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_older_skip_claim.json | `/snapshot/asks/0` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/0/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/1/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/2/payload/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/effects/replay_events/2/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/snapshot/alerted/0/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_generation.json | `/snapshot/asks/0` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/0/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/1/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/2/payload/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/2/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/effects/replay_events/3/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/snapshot/alerted/0/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_no_sequence.json | `/snapshot/asks/0` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/0/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/1/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/2/payload/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/effects/replay_events/2/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/snapshot/alerted/0/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_orig.json | `/snapshot/asks/0` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/0/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/message/channel` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/message/channel` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/message/sender` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/message/sender` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/message/text` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/message/thread_ts` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/message/workspace` | message field | tests/watch.rs:125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/message/workspace` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/1/payload/owner` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/2/payload/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/2/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/effects/replay_events/3/payload/session` | identifier | tests/watch.rs:18-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/snapshot/alerted/0/ask` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
| traces/pair_c_same_skip_claim.json | `/snapshot/asks/0` | identifier | src/watch/mod.rs:404; tests/watch.rs:15-19,125-148 | d35d35a9d75c7eff6cd97eae8511c7e825c34e73 |
