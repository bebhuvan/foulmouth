# Taxonomy & Multilingual Scope (`v1.0`)

Taboo speech cannot be flattened into a single shelf labeled "bad words." A Quebec liturgical oath, a Dutch typhus curse, an affectionate Australian pub greeting, a Porteño reversed syllable, and a racial epithet operate by completely different social rules.

*Vulgar Tongue* classifies every headword along **two independent axes**—**Pragmatic Category** (*how speakers wield it*) and **Taboo Source Domain** (*what cultural nerve it taps*)—plus a **Boot Language Matrix** spanning 20 deeply attested language ecosystems.

---

## Axis 1: Pragmatic Categories (`categories`)

Every entry carries one primary and zero or more secondary pragmatic tags:

| Slug | Label | What It Captures | Representative Examples |
| :--- | :--- | :--- | :--- |
| `obscenity` | **Core Obscenities** | High-voltage taboo words historically policed by broadcast censors, courts, or strong social taboo. | EN *fuck*, *cunt*; RU *хуй*, *пизда*, *ебать*; ES *coño*, *joder* |
| `vulgarity` | **Everyday Vulgarities** | Earthy, unvarnished, coarse speech touching bodily or low-register life without maximum taboo voltage. | EN *ass*, *crap*, *piss*; FR *merde*; DE *Scheiße*; JA *くそ (kuso)* |
| `slang` | **Vernacular & Street Slang** | Fast-mutating informal coinages, figurative street shorthand, youth and subcultural vocabulary. | EN *knackered*, *skint*; ES-MX *chido*, *güey*; FR *kiffer*; HI *jugaad*, *bakchodi* |
| `affectionate_profanity` | **Warm, Comic & Endearing Profanity** | Taboo words flipped by intimacy, admiration, awe, or camaraderie into warmth, praise, and love. | EN-AU *good cunt*; EN *magnificent bastard*; HI *aur bhenchod!* (between close friends); ES *¡qué cabrón!* |
| `blasphemy_and_oaths` | **Religious Oaths & Blasphemy** | Profaning or invoking deities, church vessels, sacraments, saints, or damnation. | FR-CA *tabarnak*, *câlice*, *ostie*; IT *porco Dio*, *mannaggia*; ES *me cago en la hostia* |
| `minced_oath_and_euphemism` | **Minced Oaths, Detours & Algospeak** | Phonetic dodges, polite disguises, euphemism-treadmill replacements, and censorship evasions. | EN *zounds*, *gosh*, *fudge*, *unalive*; FR *sacrebleu*, *purée*; ZH *草泥马 (cǎonímǎ)* |
| `creative_insult_and_roast` | **Creative Insults & Verbal Dueling** | Artful abuse, compound roasts, ritualized trading of insults (*the dozens*, *flyting*), and poetic mockery. | EN-SCT *bawbag*, *weapons-grade plum*; ES *comemierda*; TR *amına koyayım* riffs; AR genealogical burns |
| `curse_and_malediction` | **Curses & Maledictions** | Explicit wishes of disease, ruin, death, or cosmic misfortune upon a person, object, or situation. | NL *krijg de tering / tyfus*; YUE *仆街 (puk1 gaai1)*; AR *yikhrib beitak*; PL *cholera jasna* |
| `cant_argot_and_cryptolect` | **Cant, Argot & Coded Street Speech** | Underworld, occupational, reversed-syllable, or rhyming speech partly built to baffle outsiders. | FR *verlan* (*chelou*, *keuf*); ES-AR *lunfardo / vesre* (*feca*, *boludo*); EN Polari, Cockney rhyming slang, 18c thieves' cant |
| `intensifier_and_expletive` | **Pure Intensifiers & Discourse Punctuation** | Taboo words bleached of literal meaning and deployed as rhythmic emphasis, infixes, or sentence commas. | EN *abso-fucking-lutely*, *bloody*; RU *бля* (discourse particle); PL *kurwa* as universal comma |
| `reclaimed_term` | **Reclaimed & Inverted Labels** | Stigmatized labels seized by the targeted community and turned into insider pride, defiance, or solidarity. | EN *queer*, *dyke*, *bitch* (in-group); ES-MX/US *Chicano* |
| `slur_and_epithet` | **Slurs & Group Epithets** *(Gated or Contextual)* | Terms forged or wielded to demean, dehumanize, or subordinate groups by race, ethnicity, caste, faith, gender/sexuality, or disability. | Governed by `safety.access_tier` (`gated_slur` for primarily dehumanizing slurs; `contextual_reclaimed` when paired with `reclaimed_term` for widely reclaimed dual-life terms). |

---

## Axis 2: Taboo Source Domains (`taboo_domains`)

Cross-referencing pragmatic categories with source domains reveals the cultural blueprint of every language:

1. `sex_and_genitalia` — Coitus, sexual anatomy, transgression, potency, and impotence.
2. `scatology_and_body` — Feces, urine, flatulence, sweat, blood, and bodily indignity.
3. `sacred_and_liturgical` — God, prophets, saints, sacraments, tabernacles, chalices, and hellfire.
4. `kinship_and_honor` — Mothers, sisters, fathers, cuckoldry, illegitimacy, and family lineage.
5. `disease_and_mortality` — Plague, cholera, typhus, tuberculosis, cancer, rot, and sudden death.
6. `animality_and_dehumanization` — Dogs, pigs, donkeys, turtles/eggs (ZH *王八蛋*), vermin, and parasites.
7. `intellect_and_folly` — Stupidity, gullibility, madness, and theatrical incompetence.
8. `class_crime_and_vice` — Hustling, poverty, prisons, intoxication, and street survival.
9. `group_identity_and_bigotry` — Race, caste, ethnicity, nationality, religion, gender, sexuality, and disability.

---

## Boot Language Matrix (Day-One Multilingual Coverage)

Selected for deep sociolinguistic richness and strong representation in frontier multilingual models, with explicit regional variety tracking (`BCP-47`):

1. **English (`en`)** — US (`en-US`), UK/Cockney/Northern (`en-GB`), Scottish (`en-GB-scotland`), Irish (`en-IE`), Australian/NZ (`en-AU`, `en-NZ`), AAVE (`en-US-x-aave`), Indian English (`en-IN`), Nigerian/West African (`en-NG`).
2. **Spanish (`es`)** — Peninsular (`es-ES`), Mexican (`es-MX`), Rioplatense/Lunfardo (`es-AR`), Caribbean (`es-CU`, `es-PR`, `es-DO`), Colombian (`es-CO`).
3. **French (`fr`)** — Metropolitan & *verlan* (`fr-FR`), Québécois *sacres* (`fr-CA`), West/North African French (`fr-CI`, `fr-DZ`).
4. **Hindi & Urdu (`hi`, `ur`)** — North Indian Hindustani street continuum, Delhi/UP/Punjab registers, Bambaiya/Tapori (`hi-IN`, `ur-PK`).
5. **Russian (`ru`)** — *Mat* (*мат*) core roots and prolific prefix/suffix derivations, prison *fenya* (*феня*).
6. **Arabic (`ar`)** — Egyptian (`arz` / `ar-EG`), Levantine (`apc` / `ar-LB`, `ar-SY`), Gulf (`afb`), Maghrebi/Darija (`ary`), Classical/MSA roots (`ar`).
7. **Mandarin Chinese (`cmn` / `zh`)** — Mainland (`zh-CN`, Beijing *erhua*, Dongbei, Sichuanese crossovers), Taiwan (`zh-TW`), internet homophone puns.
8. **Cantonese (`yue` / `zh-HK`)** — Hong Kong & Guangdong street vernacular, classic "Five Vulgar Characters" (*廣東話粗口*).
9. **Japanese (`ja`)** — Standard Tokyo (`ja-JP`), Kansai-ben (`ja-x-kansai`), pronoun/register-drop insults (*kisama*, *temē*), yakuza/subcultural slang.
10. **Tamil (`ta`)** — Chennai *Madras Bashai*, Madurai/Kongu registers, Jaffna Tamil (`ta-IN`, `ta-LK`).
11. **Portuguese (`pt`)** — Brazilian (`pt-BR`) & European (`pt-PT`).
12. **German (`de`)** — Germany (`de-DE`, Berlin *Schnauze*), Austrian/Viennese *Grant* (`de-AT`), Swiss (`de-CH`).
13. **Italian (`it`)** — Standard & regional *bestemmie* / Tuscan, Romanesco, Neapolitan, Venetian (`it-IT`).
14. **Korean (`ko`)** — Contemporary Seoul slang, phonetic intensifiers (*ssibal* → *ssibang*, *jonna*), historical *ssangnyeon/nom* caste-era roots (`ko-KR`).
15. **Turkish (`tr`)** — Istanbul vernacular, elaborate suffixing curses, Rhyming/slang *argo* (`tr-TR`).
16. **Polish (`pl`)** — Morphological gymnastics around *kurwa*, *pierdolić*, *cholera* (`pl-PL`).
17. **Dutch (`nl`)** — Netherlands disease-curse system (`nl-NL`) contrasted with Flemish Catholic/bodily swearing (`nl-BE`).
