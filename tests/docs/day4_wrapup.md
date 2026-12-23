Chaliye, aaj ko ek **kahani** ki tarah dekhte hain. Har chapter mein ek masla aayega aur ek file us ka hal karegi. Aakhir mein ek table hai jo batayegi ke kaunsa chapter kis interview sawal se jurta hai.

---

# 📖 "Rabta aur Jaadui Library"

**Kirdaar:**

- **Rabta:** hamara bot
- **Ahmed:** customer
- **PakShop ke maalik**
- **Librarian:** aaj ka naya hero 📚

---

## Chapter 0: Day 3 tak ki kahani 🕰️

Day 3 tak Rabta kaafi **hoshiyar** ho chuka tha. Us ke paas do cheezen thin:

- 📒 **Orders ka register** (tool): "ORD-1002 kahan hai?" poocho to foran database se dekh kar bata deta.
- 📄 **Ek page ki diary** (prompt): jis mein sirf 4 policies likhi thin: PKR 250, 3 se 5 din, 7 din ka return, aur COD.

Ek din **PakShop ke maalik** ne nayi policies bana din: 6 mahine ki warranty, 5,000 se upar free delivery, aur kharab saman 48 ghante mein report karna. Lekin ye sab Rabta ki diary mein **thi hi nahi.**

Ahmed aaya aur poocha: _"kya 5000 se upar delivery free hai?"_

Rabta ne diary dekhi. Us mein sirf "PKR 250" likha tha. Aur us ne **poore yaqeen se** kaha:

> "Nahi! Delivery **hamesha** PKR 250 hai, koi free delivery nahi."

Ye jhoot tha. 😱 Phir Ahmed ne poocha ke kharab saman kab tak report karna hai. Rabta ne diary mein "7 din ka return" dekha aur kaha: _"**7 din**."_ Ye bhi ghalat tha, asal had 48 ghante thi.

**Do bimariyan saamne aayin:**

- 🤒 **"Jo diary mein nahi, wo hai hi nahi"**: overgeneralization
- 🤒 **"Do milti julti baatein mila do"**: conflation

Aur ek chhoti bimari bhi thi: Ahmed Roman Urdu mein poochta, aur Rabta kabhi kabhi **English** mein jawab de deta.

> 📌 Ye sab hum ne **naapa**: 3 mein se 2 jawab jhoote. Ye hamara **baseline** tha.

**Hal kya tha?** Ek page ki diary mein sab kuch nahi likha ja sakta. Rabta ko ek **poori library** chahiye thi, aur ek **librarian** jo sahi page dhoond kar de. Yahin se aaj ki kahani shuru hoti hai. 👇

---

## Chapter 1: Library ki kitaabein 📚

**Masla:** policies kahin likhi hi nahi thin.

**Hal:** `app/knowledge/pakshop/` mein 4 kitaabein: `returns_and_refunds.md`, `warranty.md`, `shipping_and_delivery.md` aur `payments.md`.

Har kitaab mein `##` headings hain, aur har heading ke neeche **ek hi mauzoo**. Har business ka **apna shelf** hai, taa ke clinic ki kitaab PakShop ke customer ko na mile (data isolation).

---

## Chapter 2: Kitaab ko cards mein todna ✂️

**Masla:** Ahmed ko "refund" ka sawal poochne par poori kitaab nahi chahiye, sirf ek page.

**Hal:** `rag.py` → `chunk_markdown()`
Librarian ne har kitaab ko **index cards** mein tod diya. Har heading ek card bani, aur kul **17 cards** bane.

Har card par ek **mohar** bhi lagi: _"Returns and Refunds Policy > Damaged or wrong item"_. Is mohar ke bagair "48 hours" wala card akele mein bematlab tha (contextual header).

Aur agar koi card bohat lamba ho, to `split_long_text()` use kaat deta hai, lekin **kinare thore ek doosre par** chadha kar, taa ke koi jumla beech mein na kate (overlap).

---

## Chapter 3: Matlab ka naqsha 🗺️

**Masla:** Ahmed likhta hai _"warranty kitni hai?"_, aur card par likha hai _"6-month warranty"_. Alfaaz alag hain, aur zubaan bhi alag. Librarian **kaise** pehchane ke ye dono ek hi baat hain?

**Hal:** `rag.py` → `embed_texts()`
Har card ko **matlab ke naqshe** par ek jagah di gayi, yani 384 numbers ki ek list (embedding). Ek jaise matlab wale cards naqshe par **paas paas** hote hain.

`cosine_similarity()` naapta hai ke do cards **kitne qareeb** hain: 1.0 matlab bilkul ek jaisa, aur 0 matlab koi talluq nahi.

### 🎭 Chhota sa drama: chaabiyon ki gadbad

Naqsha banane ke liye pehle **OpenAI** ka darwaza khatkhataya, lekin pata chala ke Rabta asal mein **Groq** ke ghar mein reh raha tha, aur wahan naqsha banane wala hai hi nahi (404). Phir OpenAI ki chaabi Groq ke taale mein lagayi (401). Phir ghalat naam ka model manga (400)...

Aakhir mein faisla hua ke **naqsha banane wala apne ghar mein hi** rakha jaye, yani local MiniLM model (`get_local_model()`). Wo subah **pehli dafa** zaroorat par jaagta hai aur phir jaaga hi rehta hai (lazy loading).

**Is drama ka sabaq:** teen darwaze badle, lekin **code ki ek line nahi badli**, sirf `.env` badla (provider abstraction). 😎

---

## Chapter 4: Librarian ki fehrist 📋

**Masla:** har sawal par 17 cards ka naqsha **dobara** banana, phir 5,000 cards ka? Bohat slow hota.

**Hal:** `index_knowledge.py` + `models.py` → `KnowledgeChunk`
Librarian ne **ek dafa** saare cards ka naqsha bana kar ek **fehrist** (`knowledge_chunks` table) mein likh diya. Ab har sawal par sirf **sawal ka** naqsha banta hai.

Librarian ke 3 usool hain:

- 🛡️ **Purani fehrist tab tak nahi phenki jab tak nayi tayyar na ho jaye.** Embeddings pehle banti hain, aur delete aur insert ek saath hote hain (atomicity).
- 🔁 **10 dafa fehrist banao, phir bhi 17 hi cards** (idempotent).
- 🏷️ **Har card par likha hai ke kis naqshe se bana** (`embedding_model`), taa ke kal naqsha badle to pata chal jaye.

---

## Chapter 5: Talaash 🔍

**Masla:** sawal aaya, to fehrist mein se **sahi** card kaise nikle?

**Hal:** `rag.py` → `search_knowledge()`
Sawal ka naqsha banao, saare cards se milao, aur **sab se qareeb 3** nikalo (top-k).

Lekin ek din kisi ne poocha: _"pizza kaise banta hai?"_ 🍕 Librarian ne phir bhi koi "qareeb tareen" card de diya. Is liye **had** lagayi gayi: bohat door ka card mat do (threshold).

Had kitni rakhein? Librarian ne **imtihaan** liya:

```
Sahi cards ka sab se kam score:     0.382
Pizza ka sab se zyada score:        0.135
```

0.35 ki had sahi cards ke **bohat qareeb** thi. Is liye nayi had **0.25** rakhi gayi, beech mein, taa ke dono taraf gunjaish rahe (calibration).

Aur agar koi **purane naqshe** wala card mile, to librarian foran ruk jata hai aur kehta hai: _"pehle fehrist dobara banao!"_ (model check, fail-fast).

---

## Chapter 6: Rabta ka apna librarian 🤝

**Masla:** librarian tayyar hai, lekin Rabta use **bula** nahi sakta.

**Hal:** `tools.py` → `search_policies()` + `SEARCH_POLICIES_TOOL`
Ab Rabta khud faisla karta hai: _"ye policy ka sawal hai, librarian ko bulata hoon"_ (agentic RAG).

Aur ek **chalaaki** bhi ki: Rabta librarian ko parchi **English** mein likh kar deta hai (query rewriting), kyunke librarian Roman Urdu kam samajhta hai:

```
"damaged item kitne din mein report karna hai?"  →  0.382  😬
"how long to report damaged item"                →  0.589  🎉
```

Librarian ko kuch na mile, to wo saaf kehta hai `found: false`. Andaza nahi lagata.

Aur sab se achhi baat: Day 3 mein jo **registry** banayi thi, us ki wajah se naye helper ko jorne mein `chatbot.py` ki **ek line nahi** badli.

---

## Chapter 7: Nayi rule book 📜

**Masla:** Rabta ki purani diary mein abhi bhi adhoori policies likhi thin, aur wo unhi se andaza laga leta tha.

**Hal:** `prompts/pakshop_v4.txt`
Diary se saari policies **mita** di gayin, aur us mein likha gaya:

> _"Tum policies yaad nahi rakhte. Hamesha librarian se poocho, sirf us ke card se jawab do, aur batao ke kaunsi kitaab se jawab aaya."_

(single source of truth, grounding, citation)

### 😱 Lekin phir ek naya kaand hua

Ahmed ne poocha ke keyboard kharab hai, warranty claim kaise karoon. Rabta ne:

- ek **ghara hua email** bata diya: `support@pakshop.com`,
- kaha "8 din pehle deliver hua", jabke asal mein 13 din guzre the,
- aur warranty ke sawal par return ki baat le aaya.

**Hal:** `pakshop_v5.txt` + `tools.py`

- Rule book mein naya qanoon: **"Kabhi contact details mat gharo."**
- **Parchi par saaf likho:** tool ka field `delivery_days` gol mol tha, aur Rabta ne us ka ulta matlab le liya tha. Naya naam `days_from_order_to_delivery` hai, aur `days_since_delivery` ka hisaab **Python** karta hai.

> 💡 **Sabaq:** tool ki parchi bhi Rabta ke liye ek **prompt** hai.

---

## Chapter 8: Zubaan pehchanne wala 👂

**Masla:** Ahmed Roman Urdu mein poochta, aur Rabta **teesri dafa** English mein jawab de raha tha. Urdu script to huroof se pehchani ja sakti hai, lekin Roman Urdu aur English **same huroof** use karte hain.

**Hal:** `chatbot.py` → `looks_like_roman_urdu()`
Ek chhota sa **lughat**: _hai, kya, mera, kaise, kitni..._. Agar Ahmed ke message mein in mein se koi lafz ho, to wo Roman Urdu hai, aur Rabta ko saaf hukam milta hai: _"Roman Urdu mein jawab do, English mein NAHI."_

(lexicon-based language identification)

---

## Chapter 9: Climax 🎬

Ahmed **wahi teen sawal** dobara poochta hai:

| Sawal               | Pehle 😱                | Ab 🎉                                        |
| ------------------- | ----------------------- | -------------------------------------------- |
| Warranty kitni hai? | "Pata nahi"             | **6 mahine**, Warranty policy ke mutabiq     |
| 5000 se upar free?  | "**Nahi**, hamesha 250" | **"Haan, free"**, Shipping policy ke mutabiq |
| Damaged kab tak?    | "**7 din**"             | **"48 ghante"**, Returns policy ke mutabiq   |

**0/3 → 3/3.** Sahi facts, sahi zubaan, aur saath mein source bhi. 🏆

---

## Chapter 10: Imtihaan ka register 📊

**Masla:** aaj sab theek hai, lekin kal koi prompt ya model badla aur purani bimariyan **chupke se wapis** aa gayin to?

**Hal:**

- `eval/retrieval_cases.json` + `scripts/eval_retrieval.py`: librarian ka imtihaan, ek hi sawal Roman Urdu aur English mein:
  ```
  English      Hit@1 100%
  Roman Urdu   Hit@1  86%    ← number ne kamzori saabit kar di
  ```
- `eval/chat_cases.json`: Rabta ka imtihaan. Har **asli ghalti** ek case ban gayi: ghara hua email (`"@"`), photos ka mel, tracking number ka wada.

> 📌 **Jo ghalti ek dafa mile, wo hamesha ke liye imtihaan ka sawal ban jati hai.**

---

## Epilogue: Naye librarian ke liye chaabiyon ki list 🔑

**Masla:** kal koi naya developer aaye, ya hum deploy karein, to use kaise pata chale ke kaunsi settings chahiye? `.env` to GitHub par jati hi nahi.

**Hal:** `.env.example`. Is mein saari chaabiyon ke **naam** hain, lekin asli chaabi koi nahi.

---

# 🗂️ Aaj ki files aur un ka maqsad

| File                                           | Kahani mein                 | Maqsad                                               |
| ---------------------------------------------- | --------------------------- | ---------------------------------------------------- |
| `app/knowledge/pakshop/*.md`                   | Library ki kitaabein        | Policies ka source of truth                          |
| `rag.py` → `chunk_markdown`, `split_long_text` | Cards banana                | Chunking, headers, overlap                           |
| `rag.py` → `embed_texts`, `get_local_model`    | Matlab ka naqsha            | Embeddings, provider abstraction, lazy loading       |
| `rag.py` → `cosine_similarity`                 | Do cards kitne qareeb       | Similarity naapna                                    |
| `models.py` → `KnowledgeChunk`                 | Fehrist ke khaane           | Tukre + embedding + model ka naam                    |
| `index_knowledge.py`                           | Librarian ka fehrist banana | Atomic aur idempotent indexing                       |
| `rag.py` → `search_knowledge`                  | Talaash                     | Top-k, threshold, model check                        |
| `tools.py` → `search_policies`                 | Rabta ka apna librarian     | Agentic RAG, English query                           |
| `tools.py` → naye field naam                   | Saaf parchi                 | Tool output bhi prompt hai                           |
| `prompts/pakshop_v4.txt`, `v5.txt`             | Nayi rule book              | Grounding, citation, koi ghari hui baat nahi         |
| `chatbot.py` → `looks_like_roman_urdu`         | Zubaan pehchanne wala       | Roman Urdu ki pehchaan                               |
| `scripts/*_demo.py`                            | Librarian ki practice       | Embedding, search aur tool ko apni aankhon se dekhna |
| `eval/*.json`, `eval_retrieval.py`             | Imtihaan ka register        | Hit@k, MRR, slicing, regression                      |
| `.env.example`                                 | Chaabiyon ki list           | Settings ke naam, bina asli key ke                   |

---

# 🔗 Kahani se interview sawal tak

| Chapter                  | Day 4 ke sawal                           |
| ------------------------ | ---------------------------------------- |
| Poori kahani             | Q1, Q2, Q3 (RAG kya hai, kyun, do hisse) |
| 0. Bimariyan + baseline  | Q5                                       |
| 1. Kitaabein             | Q4                                       |
| 2. Cards                 | Q6, Q7, Q8                               |
| 3. Naqsha + drama        | Q9, Q10, Q11, Q12, Pro 1                 |
| 4. Fehrist               | Q13, Q14                                 |
| 5. Talaash + pizza       | Q15, Q16, Pro 5                          |
| 6. Apna librarian        | Q17                                      |
| 7. Rule book + kaand     | Q18, Pro 2, Pro 3                        |
| 8. Zubaan pehchanne wala | Pro 4                                    |
| 9. Climax                | Q5 (0/3 → 3/3)                           |
| 10. Imtihaan             | Q19, Q20                                 |
| Epilogue                 | Pro 7                                    |

---

## 🧠 Yaad rakhne ki ek line

> **Kitaab → Cards → Naqsha → Fehrist → Talaash → Librarian → Rule book → Imtihaan**

Interview mein koi bhi RAG ka sawal aaye, to bas ye line yaad karein aur poochein: _"Ye sawal kahani ke kis chapter ka hai?"_ Jawab khud yaad aa jayega. 😊
