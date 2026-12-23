Ye raha **Day 3 ka wrap-up**, bilkul Day 4 wale andaaz mein. Ye kahani wahin khatam hoti hai jahan se Day 4 ki kahani shuru hoti hai, is liye dono mil kar **ek lambi kahani** ban jati hain. 🔗

---

# 📖 "Rabta ko Pehla Auzaar Mila"

**Kirdaar:**

- **Rabta:** hamara bot
- **Ahmed:** customer
- **Sara:** doosri customer
- **PakShop ke maalik**

---

## Chapter 0: Day 2 tak ki kahani 🕰️

Day 2 tak Rabta kaafi kuch kar leta tha:

- 🧠 Ahmed ka **naam yaad** rakhta tha, server restart ke baad bhi.
- 📄 Complaint ki **file** parh kar us ka khulasa bana deta tha.
- ⏳ Lamba kaam **background** mein kar leta tha (jobs).

Lekin **chaar masle** the:

1. 🧠 Rabta ka **saara dimaagh receptionist ki mez par** pada tha. History, AI aur save karna, sab `chat.py` mein tha. Kal WhatsApp aata, to yahi sab **copy-paste** karna parta.
2. 🚪 Aane wali website (Next.js) ke liye **darwaza band** tha. Browser us ki request hi rok deta.
3. 🏪 Sirf **do dukaanein** thin: PakShop aur clinic.
4. 📦 Sab se bara masla: Ahmed ne poocha _"mera order ORD-1002 kahan hai?"_, aur Rabta ke paas **orders ka koi register hi nahi tha.** Wo ya to kehta "pata nahi", ya phir **andaza** laga leta.

**Hal kya tha?** Rabta ko ek **auzaar (tool)** chahiye tha, jis se wo khud register dekh sake. Lekin us se pehle ghar ki thori safai zaroori thi. 👇

---

## Chapter 1: Naya kamra 🌿

**Masla:** aaj Rabta ke dil (`chat.py`) mein bari tabdeeliyan hongi. Kuch toota, to **chalta hua project** bhi toot jayega.

**Hal:** branch `feature/tool-calling`. Saara kaam ek **alag kamre** mein hoga, aur `main` mehfooz rahega. Kamra banane se pehle `git pull` kiya, taa ke kaam **taaza code** se shuru ho.

---

## Chapter 2: Dimaagh ko alag kamra 🧠

**Masla:** receptionist (`chat.py`) khud hi doctor ka kaam bhi kar raha tha.

**Hal:** `services/chat_service.py` → `handle_chat()` aur `get_recent_history()`
Dimaagh ko apna kamra mil gaya, aur receptionist ab sirf **3 lines** ka reh gaya (thin router).

Do samajhdari ke faisle bhi kiye:

- `handle_chat` ko `ChatRequest` (HTTP ka form) nahi diya, **saada data** diya, taa ke kal WhatsApp bhi isay bula sake (decoupling).
- `5` ko naam diya: `HISTORY_LIMIT` (magic number ka ilaaj).

**Saboot ke kuch nahi toota:** 9 tests pehle bhi pass the, baad mein bhi. Ye refactoring hai.

### 😅 Chhota sa jhatka

Tests ne kaha `AttributeError: chat has no attribute generate_response`. Wajah ye thi ke AI ab `chat_service` bulata hai, `chat` nahi. Day 2 ka usool kaam aaya: **wahan patch karo jahan function use hota hai.**

---

## Chapter 3: Darwaze par guard 🛡️

**Masla:** Next.js `localhost:3000` par hoga aur backend `localhost:8000` par. Sirf port alag hone se browser inhein **do alag ghar** samajhta hai aur request rok deta hai.

**Hal:** `main.py` → `CORSMiddleware`
Darwaze par ek **guard** khara kiya, jis ke paas mehmanon ki list hai (`ALLOWED_ORIGINS` `.env` mein).

Imtihaan `curl` se liya:

- `localhost:3000` aaya → guard ne ijazat nama diya ✅
- `evil-site.com` aaya → koi ijazat nahi ❌

**Bara raaz:** ye guard **sirf browser** ki baat maanta hai. `curl` ko phir bhi jawab mil gaya. CORS **security nahi** hai, asal hifazat authentication se hoti hai.

Aur Swagger mein ye masla kabhi kyun nahi aaya? Kyunke Swagger khud **usi ghar** (8000) mein rehta hai.

---

## Chapter 4: Teesri dukaan 🎓

**Masla:** CDGAI interview mein dikhana tha ke Rabta **university** ke liye bhi kaam kar sakta hai.

**Hal:** `prompts/university_v1.txt`. Code ki ek line nahi badli, sirf **ek nayi rule book** aayi.

Rule book ke **teen hisse**: pehchaan, maloomat (PKR 85,000, 14 din) aur qawaid. Kuch khaas qawaid:

- _"Main kisi ka record nahi dekh sakta"_, taa ke bot "aap ki fee jama ho gayi" jaisa jhoot na bole.
- _"Koi wada nahi"_, kyunke Air Canada ke bot ki ghari hui policy ki zimmedari company ko leni pari thi.

**Library ka imtihaan:** "library kitne baje band hoti hai?" Ye maloomat rule book mein thi hi nahi. Rabta ne **koi time nahi ghara** (confidence calibration). ✅

---

## Chapter 5: Orders ka register 📦

**Masla:** orders kahin the hi nahi.

**Hal:** `models.py` → `Order`, aur `app/seed.py`
Chaar namoone ke orders banaye, aur har ek ka status alag rakha:

```
ORD-1001  delivered  (1 Dec → 9 Dec, 8 din)   ← complaint.txt wala keyboard
ORD-1002  shipped
ORD-1003  pending
ORD-1004  cancelled
```

Seed script **idempotent** hai: dobara chalao to "0 new orders". Aur `python -m app.seed` se chalti hai, kyunke `python app/seed.py` ko `app` milta hi nahi.

**Ek khaas baat:** `chatbot.db` GitHub par nahi jati, lekin **data ki recipe** (seed script) jati hai.

---

## Chapter 6: Pehla auzaar 🔧

**Masla:** AI database ko **chhoo nahi sakta.** Wo sirf text parhta aur likhta hai.

**Hal:** `tools.py` → `get_order_status()`. Ek **aam Python function**, jise AI istemal karne ke liye **maang** sakta hai.

Is auzaar mein chaar hifazati usool hain:

- 🧹 **ID saaf karo:** `"ord-1002 "` → `"ORD-1002"`, aur `"1003"` → `"ORD-1003"`
- 🚧 **Shakal check karo:** `"hello"` ko regex `^ORD-\d{4}$` pehle hi rok deta hai. **AI ka output bhi untrusted input hai.**
- 🤐 **Sirf zaroori maloomat do:** `customer_name` kabhi wapis nahi jata, taa ke koi `ORD-1002` likh kar Sara ka naam na jaan sake (data minimization).
- 📨 **Error data hai, crash nahi:** `{"found": False, ...}`, taa ke AI shaistagi se samjha sake.

Aur `delivery_days` ka hisaab **Python** ne kiya. LLM ke hisaab par bharosa nahi.

---

## Chapter 7: Auzaar ka visiting card 🪪

**Masla:** AI Python code parh hi nahi sakta. Use kaise pata chale ke auzaar mojood hai?

**Hal:** `tools.py` → `ORDER_STATUS_TOOL`, yani JSON mein auzaar ka **visiting card**.

- **Description sab se ahem hai.** AI isi ko parh kar faisla karta hai ke auzaar kab bulana hai.
- `strict: True` shakal ki guarantee deta hai, lekin **sahi value** ki nahi. Is liye regex wali diwaar bhi rakhi (defense in depth).

Saath mein `pakshop_v2.txt` bhi aayi: _"order ka andaza mat lagao, ID na ho to maango."_ Purani `v1` ko edit nahi kiya, **naya version** banaya.

---

## Chapter 8: Pehli mulaqat ❤️

**Masla:** card aur auzaar dono tayyar hain, lekin dono ki **mulaqat** nahi hui.

**Hal:** `chatbot.py` mein **tool loop**, aur `tools.py` mein `run_tool()` + `TOOL_FUNCTIONS`

```
① Sawal + auzaaron ki list AI ko
② AI: "get_order_status('ORD-1002') chalao"     ← sirf darkhwast
③ HAMARA code chalata hai
④ Result call_id (parchi number) ke saath wapis
⑤ AI jawab banata hai
```

Teen hifazatein:

- 📋 **Registry = allowlist:** `"delete_all_orders"`? Wo list mein hi nahi.
- 🔁 **`MAX_TOOL_ROUNDS = 3`:** loop hamesha nahi chalega, aur paise nahi jalenge.
- 🔖 **`call_id`:** kaunsa result kis darkhwast ka hai.

### 😅 Doosra jhatka

`generate_response` ko `db` diya, aur tests toot gaye, kyunke **nakli function** abhi bhi purane signature par tha. Mock aur asli function ka signature **match** hona chahiye. Aap ne kaha "isko full replace tum karo", aur poori test file saaf ho gayi. **14 passed.**

### 🎉 Pehli dafa Swagger mein jaadu

Terminal par pehli dafa ye line chamki:

```
[TOOL CALL] get_order_status({"order_id":"ORD-1002"})
```

Aur "delivery charges kitne hain?" par **koi tool nahi bulaya**. Rabta ne **khud faisla** kiya ke yahan auzaar ki zaroorat nahi. Agentic AI ka pehla qadam yahi tha. 🤖

---

## Chapter 9: Zubaan aur tareekhon ka kaand 😱

Sab kuch sahi lag raha tha, jab tak aap ne jawab **dhyan se nahi parhe:**

**Kaand 1:** Ahmed ne Roman Urdu mein poocha, aur jawab aaya **اردو script** mein. Rabta ke liye Roman Urdu aur Urdu "ek hi zubaan" thin.

**Kaand 2:** ORD-1003 (pending) ke liye Rabta ne kaha _"23–27 December tak mil jayega."_ Ye usne **khud ghara** tha. 26 aur 27 weekend hain, aur 25 ko Quaid-e-Azam Day ki chhutti hai. Aur order to abhi nikla bhi nahi tha!

**Pehla ilaaj:** `pakshop_v3.txt`. Script ka saaf qanoon ek misaal ke saath, aur khud tareekhein ghadne par pabandi. **Tareekhein phir nahi ghari gayin.** ✅

**Lekin script phir bhi Urdu aati rahi!** 🤔

- **Wajah 1:** test purane session (`v3b`) mein ho raha tha, jahan pichle jawab Urdu mein the. Rabta **pichle andaaz ki naqal** kar raha tha (history contamination).
- **Wajah 2:** prompt sirf **darkhwast** hai, guarantee nahi.

**Doosra ilaaj, code se:** `chatbot.py`

- `script_instruction()`: Unicode range se script **pakki** pehchano, aur har sawal ke saath saaf hukam do.
- `ensure_script()`: jawab aane ke **baad** check karo. Roman Urdu sawal par Urdu jawab aaye, to dobara likhwao (output validation). `[SCRIPT FIX]` 🛡️

### 😅 Teesra jhatka

`ensure_script` **ghalat jagah aur ghalat indentation** mein paste ho gaya, aur `script_instruction` file mein tha hi nahi. Poori `chatbot.py` dobara saaf likhi gayi. Sabaq ye mila ke **Python mein indentation hi dhancha hai.**

**🔎 Pro catch:** jawab mein `ORD‑9999` ka dash **khaas Unicode dash** tha. Customer isay copy kar ke bheje, to regex fail ho jata (text normalization).

---

## Chapter 10: Bara imtihaan 🧪

**Masla:** itni tabdeeliyon ke baad Day 1 aur 2 ki koi cheez chupke se toot to nahi gayi?

**Hal:** **20 Swagger checks** (regression testing): memory, history, rating 10 → 422, upload, jobs, orders, scripts aur English.

Aur sab se ahem kaam: `eval/chat_cases.json`. Aaj ki **har ghalti** ek imtihaan ka sawal ban gayi: script, tareekhein, ID ke bagair sawal, aur Unicode dash.

**Ek kamzori bhi khud pakri:** saare auzaar **har dukaan** ko ja rahe hain, yahan tak ke university ko bhi order wala auzaar mil jata hai. Behtar design **per-business tools** ka hai.

---

## Chapter 11: Kamre ka kaam ghar mein 🏠

**Hal:** Pull Request. Description mein **kya, kyun, kaise test, aur kya kamzoriyan**. Phir khud review kiya, merge kiya aur branch delete ki. `main` par **15 passed.**

---

## 🎬 Climax: pehle aur ab

Ahmed poochta hai: _"ORD-1003 kab ayega?"_

|                | Day 2 tak 😐          | Day 3 ke baad 🎉                                      |
| -------------- | --------------------- | ----------------------------------------------------- |
| Order ka pata? | ❌ Register hi nahi   | ✅ Tool se database dekha                             |
| Jawab          | "Pata nahi" ya andaza | **"Pending hai"**                                     |
| Tareekhein     | —                     | **Koi ghari hui tareekh nahi**                        |
| Zubaan         | —                     | **Roman Urdu** (code se pakki)                        |
| Hifazat        | —                     | Allowlist, loop limit, ID validation, naam chhupa hua |

Aur yahin se **Day 4** shuru hota hai: orders to aa gaye, lekin **policies** abhi bhi ek page ki diary mein thin... 📄➡️📚

---

# 🗂️ Day 3 ki files aur un ka maqsad

| File                                                 | Kahani mein               | Maqsad                                                 |
| ---------------------------------------------------- | ------------------------- | ------------------------------------------------------ |
| Branch `feature/tool-calling`                        | Naya kamra                | `main` ko mehfooz rakhna                               |
| `services/chat_service.py`                           | Dimaagh ka kamra          | Service layer, decoupling, `HISTORY_LIMIT`             |
| `routers/chat.py` (patla)                            | Sirf receptionist         | Thin router                                            |
| `main.py` → `CORSMiddleware`                         | Darwaze ka guard          | Browser ko ijazat, origins `.env` se                   |
| `prompts/university_v1.txt`                          | Teesri dukaan             | Prompt ka dhancha, calibration, koi wada nahi          |
| `models.py` → `Order`                                | Orders ka register        | Live data ki table                                     |
| `app/seed.py`                                        | Register mein namoone     | Idempotent seed, `python -m`                           |
| `tools.py` → `get_order_status`                      | Pehla auzaar              | Normalize, validate, data minimization, errors as data |
| `tools.py` → `ORDER_STATUS_TOOL`                     | Visiting card             | Description, schema, `strict`                          |
| `tools.py` → `TOOL_FUNCTIONS`, `run_tool`            | Registry                  | Allowlist, `**arguments`                               |
| `chatbot.py` → tool loop                             | Pehli mulaqat             | `call_id`, `MAX_TOOL_ROUNDS`                           |
| `prompts/pakshop_v2.txt`, `v3.txt`                   | Rule book ke naye version | Tool ke qawaid, script, tareekhon par pabandi          |
| `chatbot.py` → `script_instruction`, `ensure_script` | Zubaan ka pehredaar       | Script identification, output validation               |
| `tests/test_api.py`                                  | Robot inspector           | Mock signature, tool tests, allowlist test             |
| `eval/chat_cases.json`                               | Imtihaan ka register      | Har ghalti ek test case                                |
| Pull Request                                         | Kamre ka kaam ghar mein   | Review, merge, `main` hamesha chalti haalat mein       |

---

# 🔗 Kahani se interview sawal tak

(Day 3 ke 20 sawalon wali aap ki file ke numbers)

| Chapter                          | Day 3 ke sawal                        |
| -------------------------------- | ------------------------------------- |
| 1. Naya kamra                    | Pro 6 (PR, merge)                     |
| 2. Dimaagh alag + pehla jhatka   | Q1, Q2, Q3, Pro 3                     |
| 3. Darwaze ka guard              | Q4, Q5                                |
| 4. Teesri dukaan                 | Q7, Q8                                |
| 5. Orders ka register            | Q6                                    |
| 6. Pehla auzaar                  | Q16, Q17                              |
| 7. Visiting card                 | Q9, Q11                               |
| 8. Pehli mulaqat + doosra jhatka | Q10, Q12, Q13, Q14, Q15, Pro 3, Pro 5 |
| 9. Zubaan aur tareekhon ka kaand | Q18, Q19, Pro 1, Pro 2                |
| 10. Bara imtihaan                | Q20, Pro 4                            |
| 11. Merge                        | Pro 6                                 |

---

## 🧠 Yaad rakhne ki ek line

> **Kamra → Dimaagh alag → Darwaze ka guard → Teesri dukaan → Register → Auzaar → Visiting card → Mulaqat → Zubaan ka kaand → Imtihaan → Merge**

## 🔗 Dono kahaniyan saath

```
Day 3: Rabta ko AUZAAR mila     → orders khud dekhne laga
Day 4: Rabta ko LIBRARY mili    → policies khud dhoondne laga
Day 5: Rabta ko TEAM milegi     → complaints mil kar sambhalenge 🕵️📋✍️
```

## 📝 CV ke liye (tool calling wala hissa, past tense)

> - Built an agentic tool-calling loop on an OpenAI-compatible Responses API (Groq, gpt-oss-20b) with a tool registry allowlist, loop limit, validated arguments and privacy-minimized outputs for live order lookups; added script detection and output validation after evaluation revealed Urdu-script replies to Roman Urdu messages.
