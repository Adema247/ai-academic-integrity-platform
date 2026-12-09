# Data card - corpus toy

Near-duplicates removed: 78

| split | lang | human | ai | ai_humanized | non-native human |
|---|---|---|---|---|---|
| train | en | 52 | 20 | 16 | 31 |
| train | ru | 52 | 20 | 16 | 24 |
| train | kk | 52 | 22 | 16 | 25 |
| dev | en | 4 | 5 | 4 | 3 |
| dev | ru | 4 | 3 | 4 | 1 |
| dev | kk | 4 | 5 | 4 | 4 |
| test | en | 16 | 7 | 4 | 10 |
| test | ru | 16 | 4 | 4 | 12 |
| test | kk | 16 | 6 | 4 | 9 |
| unseen | en | 0 | 15 | 48 | 0 |
| unseen | ru | 0 | 17 | 48 | 0 |
| unseen | kk | 0 | 14 | 48 | 0 |

Generators: gpt (124), qwen (118), claude (112)
Humanizers: tool_a (108), tool_b (108)
Sources: gen:gpt (124), gen:qwen (118), gen:claude (112), uni_1 (72), uni_2 (72), uni_0 (72)

Held-out (`unseen`) texts come only from generators/humanizers never seen in training.
Human texts: collected with consent or under an open licence; names, e-mails, phones and IINs removed; authors replaced by pseudonyms.
