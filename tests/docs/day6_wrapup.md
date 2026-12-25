Ye raha **Day 6 ki kahani**. Ye wahin se shuru hoti hai jahan Day 5 khatam hua tha. 📖

---

# 📖 "Rabta ko Chehra Mila"

**Kirdaar:**

- **Rabta:** hamara bot, jis ke paas ab dimaagh, auzaar, library aur team, sab kuch hai
- **Ahmed:** customer, jo **mobile** par hai
- **Shoaib:** developer (aap 😊)
- **Strict Mode:** React ka chhupa hua **inspector** 🕵️
- **Browser:** darwaze ka **darban** 💂

---

## Chapter 0: Day 5 tak ki kahani 🕰️

Day 5 tak Rabta ke paas **sab kuch** tha: orders ka register (auzaar), policies ki library (RAG), complaints ki team (CrewAI), aur insaan ki approval.

Lekin ek bara masla tha: Rabta se baat karne ka **ek hi darwaza** tha, aur wo tha **Swagger**, jo developers ke liye hota hai. Ahmed apne mobile par Swagger kholta, JSON likhta aur "Execute" dabata? **Kabhi nahi!** 😅

Rabta ke paas **dimaagh** tha, lekin **chehra** nahi. 👇

---

## Chapter 1: Naya ghar 🏠

**Masla:** frontend ka code kahan rakhein?
**Hal:** usi repo mein ek naya kamra, `frontend/` (monorepo), aur `create-next-app` ne poora ghar khud bana diya: TypeScript, Tailwind, App Router aur Turbopack.

Ab **do terminal** chalte hain: ek mein backend (8000) aur ek mein frontend (3000). Python ka `requirements.txt` yahan `package.json` ban gaya, aur `.venv` yahan `node_modules`.

---

## Chapter 2: Pehla salam 👋

**Masla:** frontend ko pata hi nahi ke backend kahan hai.
**Hal:** `.env.local` mein `NEXT_PUBLIC_API_URL`, aur `lib/api.ts`, jo backend se baat karne ki **ek hi jagah** hai (frontend ka service layer).

Do ahem sabaq mile:

- 🔑 `NEXT_PUBLIC_` wali har cheez **browser tak** jati hai. Is liye backend ka address yahan theek hai, lekin **Groq ki key kabhi nahi**.
- ⚠️ `fetch` 404 aur 500 par **error nahi deta**. `response.ok` check na karo, to error ka paigham bhi "data" samjha jata hai.

**💂 Darban se pehli mulaqat:** Day 3 mein CORS ka darwaza khola tha, lekin sirf `curl` se dekha tha. Aaj **asli browser** aaya. Network tab mein `access-control-allow-origin: http://localhost:3000` nazar aaya. Phir tajurba kiya: origin badal kar `3001` kiya, aur darban ne **darwaza band** kar diya. Console mein laal error aaya, aur samajh aaya ke Day 3 ka kaam kyun zaroori tha! 🎯

Aur `/health` **do dafa** chala. Ye inspector (Strict Mode) ki pehli jhalak thi.

---

## Chapter 3: Pehli baat-cheet 💬

**Masla:** asli chat screen chahiye.
**Hal:** `ChatWindow.tsx`

- Ahmed ka message **foran** screen par aata hai (optimistic UI)
- Jawab aane tak "Rabta soch raha hai..."
- Send button band rehta hai, taa ke **do dafa click** se do dafa paisa na lage
- React AI ke jawab ko **khud saaf** kar ke dikhata hai, is liye `<script>` aaye bhi to chalega nahi (XSS se bachao)

### 😅 Pehla jhatka: "unstable value"

```
Next.js encountered the unstable value crypto.randomUUID() in a Client Component
```

Main ne **andaza** lagaya ke masla "secure context" ka hai, aur **ghalat** nikla! Asal raaz ye tha ke `"use client"` wala component bhi **pehle server par** chalta hai. Server ne ek ID banayi, browser ne doosri, aur dono ka HTML mel nahi khata (hydration).

**Hal:** ID **`useEffect` mein**, yani sirf browser mein aur page dikhne ke baad.

> 💡 **Sabaq:** **poora error parho, aur official docs dekho.** Andaza ghalat ho sakta hai.

---

## Chapter 4: Yaaddasht 🧠

**Masla:** refresh kiya, aur Rabta **sab bhool gaya**, jabke backend ke paas saari baatein `chatbot.db` mein mojood thin!
**Hal:** `lib/session.ts`. ID browser ki **tijori** (`localStorage`) mein, aur page khulte hi `GET /history` se purani baatein wapis.

- Database ki **ek row** = screen ke **do bubbles** (`flatMap`)
- `localStorage` kabhi kabhi error deta hai (private mode), is liye `try/catch`, taa ke chat phir bhi chale (graceful degradation)
- ⚠️ Sach ye hai ke login ke bagair yahi ID **chaabi** hai. Koi XSS ise chura sakta hai. Asal hal authentication hai

---

## Chapter 5: Parchi number 🔖

**Masla:** har jawab ke neeche rating ka button chahiye, lekin `/chat` batata hi nahi tha ke jawab database mein **kis number** par save hua.
**Hal:** backend mein `conversation_id` jora (`db.refresh` se taaza ID).

⭐ Ye **additive** tabdeeli thi, yani naya field jorna, aur is se koi purana client nahi tootta. Day 4 ka `delivery_days` ka naam badalna **breaking** tha. Backend ka schema aur frontend ka type **ek hi commit** mein badle, aur yahi monorepo ka faida hai.

---

## Chapter 6: Customer ki raye ⭐

**Hal:** `RatingButtons.tsx`. Button **foran** rang badalta hai, aur server ne save na kiya to purani haalat **wapis** (rollback). `key={index}` ki jagah har message ki **pakki ID**.

### 🕵️ Doosra jhatka: inspector ne asli bug pakra

```
Each child in a list should have a unique "key" prop.
```

Keys to unique thin, phir error kyun? Strict Mode ne effect **do dafa** chalaya, aur **dono** dafa history list mein jur gayi, yani wahi messages do dafa!

**Hal:**

- `ignore` flag ke saath **cleanup**, taa ke purani request ka jawab nazar andaz ho
- Race condition ko **sambhalne** ke bajaye **hone hi na do**: history aane tak Send band

> 💡 Inspector ne bilkul wahi kiya jis ke liye wo bana hai. Ye bug production mein **chhupi** shakal mein aata.

---

## Chapter 7: Kai chats 📂

**Masla:** ek browser mein sirf ek chat.

**⭐ Security ka faisla:** chats ki list backend mein **nahi** rakhi. Login ke bagair `GET /sessions` ka matlab hota **har customer ki chats sab ke liye khuli**. Is liye har browser sirf **apni** chats jaanta hai.

**Hal:** `ChatApp.tsx` (manager) + `Sidebar.tsx` (list)

- State ko **upar uthaya** (lifting state up)
- `key={currentId}`: chat badli, aur ChatWindow **naya** ban gaya, saaf slate ke saath
- Delete se pehle `confirm` (friction), aur 404 ko kamyabi maana (idempotent delete)
- Error ka text dhoondne ke bajaye `ApiError` ke saath **status ka number**

### 😅 Teesra jhatka

```
onFirstMessage is not a function
```

`page.tsx` abhi bhi purane `ChatWindow` ko **seedha** dikha raha tha. Aur mazedaar baat ye ke **TypeScript ne pehle hi laal lehar** se bata diya tha, lekin dev server type errors par rukta nahi. Is ke baad se `npx tsc --noEmit` aadat ban gayi.

---

## Chapter 8: Naya libaas ✨📱

**Masla:** _"Good, but not looking professional, not responsive on mobile."_ Aur Pakistan mein zyada tar log **mobile** par hi hain!

**Hal:** ek soch samajh kar bana design:

- 🎨 **Jade** rang, aur logo mein Rabta ka pehla harf **"ر"**
- 🗣️ Urdu ka sawal **daayein se baayein** (`dir="auto"`) aur **Nastaliq** mein, wahi Unicode range ke saath jo Day 3 mein backend mein thi
- 📱 Mobile par **drawer**, `h-dvh` (address bar ka masla), aur iPhone ka safe area
- ⌨️ Enter se bhejna, lekin **IME keyboard** se lafz banate waqt nahi (`isComposing`)
- 🔒 Markdown mein HTML band, aur AI ke links **clickable nahi**, kyunke model ghare hue emails aur websites bata deta hai
- ♿ `aria-live`, focus outlines, aur reduced motion ka khayal

---

## Chapter 9: Intezar ka raaz ⏱️

**Masla:** _"Waiting for response takes more time."_

**Andaza nahi, naap:** har LLM call ke saath `[LLM]` log:

```
[LLM] round 1: 0.7s, tokens=938     ← tez!
Loading weights: 100%               ← 🐢 YAHI deri thi
[LLM] round 2: 0.6s, tokens=1152    ← tez!
```

AI bilkul tez tha (`reasoning: low` ke saath). Asal deri embedding model ka **pehli dafa load** hona tha, Day 4 ki lazy loading ka **cold start**.

**Hal:** FastAPI ka `lifespan`, yani server start hote hi model **garam**. Tests mein `WARMUP_EMBEDDINGS=false`, taa ke wo slow na hon.

---

## Chapter 10: Ulte jawab 🔀

Ahmed ne kai sawal lagatar pooche, aur **multi-turn** baat-cheet ne naye masle dikhaye:

```
"free hai?"       → "Nahi, warranty free nahin hai."   ❌
"free kab ho gi?" → "...aur woh free hoti hai."        ❌ apni hi baat kaat di!
"5000?"           → English mein jawab                  ❌ zubaan badal gayi
```

Aur Urdu mein **"کی مطابق"** likha, jabke sahi **"کے مطابق"** hai (gender ki ghalti).

**Hal:**

- **Poori guftagu** se zubaan pehchano: chhota message ho, to pichle sawalon ki zubaan lo
- **Prompt v6:** ghair wazeh sawal par wazahat maango, aur "free/paid" khud mat gharo
- 📝 Note: hamare saare eval cases **ek sawal** wale hain, is liye Day 10 par **multi-turn** cases chahiyein

---

## Chapter 11: Production ka imtihaan 🧪

**Masla:** ab tak sab **dev mode** mein tha.
**Hal:** `tsc`, `lint`, `build`, aur `start` ke saath poora safar desktop aur mobile par.

⭐ **Day 11 ka sab se bara sabaq:** `NEXT_PUBLIC_API_URL` **build ke waqt** code mein pakki likhi jati hai. Vercel par ise build se **pehle** lagana hoga.

---

## Epilogue: Ghar ka pata 🗺️

Aakhir mein sawal utha: _"Deploy ke baad portfolio ka link 30 din baad bhi chalega?"_

- **Vercel:** hamesha free, aur had se zyada istemal par bill nahi, bas rukta hai. Salon wala link isi liye chal raha hai 😊
- **Azure:** 30 din ka trial, jis ke baad upgrade ya band
- **Hugging Face:** Docker ab free nahi. **Render:** 512 MB, jabke hamara backend ~1 GB ka hai
- Aur main ne apni **ghalti maani**: Vercel ki limits (2 GB, 300 second) meri soch se zyada thin. Asal rukawat **PyTorch ka size**, SQLite aur background jobs hain

**Faisla:** Azure par **seekho** (Day 11), backend ko **halka** karo (ONNX), aur lambe link ke liye **naap kar** host chuno (Day 12).

---

## 🎬 Climax: Ahmed ka tajurba, pehle aur ab

|                            | Day 5 tak 😐                     | Day 6 ke baad 🎉                                      |
| -------------------------- | -------------------------------- | ----------------------------------------------------- |
| Rabta tak kaise pohanchein | Swagger, JSON aur "Execute"      | **Mobile par ek saaf chat**                           |
| Urdu                       | JSON mein ulte seedhe characters | **RTL aur Nastaliq**                                  |
| Refresh                    | —                                | Baatein **yaad**                                      |
| Kai mauzoo                 | —                                | **Sidebar** mein alag chats                           |
| Raye dena                  | Swagger se PATCH                 | **Helpful / Not helpful**                             |
| Intezar                    | —                                | Typing dots, aur pehla jawab **cold start ke bagair** |
| Backend band ho            | —                                | "Offline" aur ek saaf paigham                         |

---

# 🗂️ Day 6 ki files aur un ka maqsad

| File                                                   | Kahani mein         | Maqsad                                              |
| ------------------------------------------------------ | ------------------- | --------------------------------------------------- |
| `frontend/` (create-next-app)                          | Naya ghar           | Monorepo mein Next.js                               |
| `frontend/.env.local`, `.env.example`                  | Backend ka pata     | `NEXT_PUBLIC_API_URL`                               |
| `lib/api.ts`                                           | Pehla salam         | Typed requests, `ApiError`, saare endpoints         |
| `lib/id.ts`                                            | Mehfooz ID          | Feature detection, `getRandomValues`                |
| `lib/session.ts`                                       | Tijori              | `localStorage`, chats ki list, graceful degradation |
| `lib/script.ts`                                        | Urdu pehchanne wala | Wahi Unicode range jo backend mein hai              |
| `components/ChatWindow.tsx`                            | Baat-cheet          | Optimistic UI, history, ratings, cleanup, Enter/IME |
| `components/ChatApp.tsx`                               | Manager             | Lifting state, `key` reset, delete, mobile drawer   |
| `components/Sidebar.tsx`                               | Chats ki list       | Nayi chat, chunna, delete                           |
| `components/RatingButtons.tsx`                         | Customer ki raye    | `aria-pressed`, 5 aur 1                             |
| `components/MessageContent.tsx`                        | Mehfooz markdown    | HTML band, links band                               |
| `components/icons.tsx`                                 | Chhote nishaan      | SVG icons, `aria-hidden`                            |
| `app/layout.tsx`, `globals.css`                        | Naya libaas         | Fonts, rang, viewport                               |
| `app/schemas.py`, `chat_service.py`, `routers/chat.py` | Parchi number       | `conversation_id`                                   |
| `services/chatbot.py`                                  | Intezar aur zubaan  | `[LLM]` logs, reasoning effort, guftagu ki zubaan   |
| `app/main.py`                                          | Warm-up             | `lifespan`, cold start ka ilaaj                     |
| `prompts/pakshop_v6.txt`                               | Ulte jawab          | Wazahat maangna, "free" na gharna                   |

---

# 🔗 Kahani se Journal 9 ke mauzoo tak

Day 6 ke interview sawal **Journal 9 (AI Apps ka Frontend)** mein aayenge, Day 7 ke baad. Kahani ke chapters un mauzoo'on se aise jurte hain:

| Chapter | Journal 9 ka mauzoo                                         |
| ------- | ----------------------------------------------------------- |
| 1, 11   | Dev vs production, `NEXT_PUBLIC` build ke waqt              |
| 2, 4    | Frontend security: keys, `localStorage`, XSS                |
| 3       | Server vs client components, SSR aur hydration              |
| 3, 6    | AI ka jawab dikhana: optimistic UI, rollback                |
| 6, 7    | State ke masle: Strict Mode, cleanup, race conditions, keys |
| 5       | API contract: TypeScript ↔ Pydantic, breaking changes       |
| 8       | Multilingual UI, responsive aur accessibility               |
| 9       | Slow AI: cold start, warm-up, TTFT                          |
| 10      | Multi-turn ke masle (NLP aur eval)                          |

---

## 🧠 Yaad rakhne ki ek line

> **Naya ghar → Pehla salam → Baat-cheet → Yaaddasht → Parchi number → Raye → Kai chats → Naya libaas → Intezar ka raaz → Ulte jawab → Production → Ghar ka pata**

## 🔗 Kahani ab tak

```
Day 3: Rabta ko AUZAAR mila      → orders khud dekhne laga
Day 4: Rabta ko LIBRARY mili     → policies khud dhoondne laga
Day 5: Rabta ko TEAM mili        → complaints mil kar, insaan ki nigrani mein
Day 6: Rabta ko CHEHRA mila      → mobile par, Urdu mein, asli app ki tarah
Day 7: Rabta ko DAFTAR milega    → complaints ka page aur admin ki mez 🗂️
```
