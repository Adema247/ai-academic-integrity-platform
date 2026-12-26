# Data card - corpus synthetic_v1

Near-duplicates removed: 1

| split | lang | human | ai | ai_humanized | non-native human |
|---|---|---|---|---|---|
| train | en | 160 | 107 | 108 | 102 |
| train | ru | 160 | 108 | 108 | 103 |
| train | kk | 160 | 108 | 108 | 107 |
| dev | en | 0 | 27 | 27 | 0 |
| dev | ru | 0 | 27 | 27 | 0 |
| dev | kk | 0 | 27 | 27 | 0 |
| test | en | 80 | 27 | 27 | 51 |
| test | ru | 80 | 27 | 27 | 57 |
| test | kk | 80 | 27 | 27 | 48 |
| unseen | en | 0 | 78 | 78 | 0 |
| unseen | ru | 0 | 78 | 78 | 0 |
| unseen | kk | 0 | 78 | 78 | 0 |

Generators: gen_x (504), gen_z (468), gen_y (467)
Humanizers: tool_a (252), tool_b (234), tool_c (234)
Sources: synthetic_students (720), gen:gen_x (504), gen:gen_z (468), gen:gen_y (467)

Held-out (`unseen`) texts come only from generators/humanizers never seen in training.
Human texts: collected with consent or under an open licence; names, e-mails, phones and IINs removed; authors replaced by pseudonyms.
