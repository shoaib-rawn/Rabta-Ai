# 📖 Day 7 wrap-up: "Rabta ko Asli Dukaan Mili"

**Kirdaar:**

- **Rabta:** hamara bot, jis ka ab chehra bhi hai aur zubaan bhi 🤖
- **Maalik sahab:** Nature's Fresh Organic Store, D-13 Islamabad, ke dukaandar 🏪
- **Bilal:** customer, jo Roman Urdu mein poochta hai: _"sarson ka tel 1 litre kitne ka hai?"_ 👨
- **Darban:** admin ka pehredaar 💂
- **Robot inspector:** pytest 🤖

---

## Chapter 0: Day 6 tak ki kahani 🕰️

Day 6 ke baad Rabta ke paas sab kuch tha: yaaddasht, auzaar, library, team, aur ek khoobsoorat chehra. Lekin ek kami thi: us ki dukaan **PakShop** ghair-haqeeqi thi. Orders nakli, policies nakli, customers nakli.

Phir ek din ek **asli** cheez aayi: Nature's Fresh ki **10 page ki price list**, 185 cheezon ke saath. Sarson ka tel, desi ghee, beri ka shehad, zaafran. Aur saath ek sawal: _"Kya Rabta is dukaan ka assistant ban sakta hai?"_

Aaj ka kaam: Rabta ko ek **asli dukaan** ka asli catalog sikhana. 👇

---

## Chapter 1: Nayi dukaan ka pata 🏪

**Masla:** Rabta ke dimaagh mein PakShop thi. Dukaan ka naam, WhatsApp, pata aur "qeematein badal sakti hain" wali shart, ye sab kahin **ek jagah** chahiye tha.

**Hal:** `app/businesses/naturesfresh.json`, ek file mein dukaan ki saari pehchaan, aur `GET /business`.

⭐ **`PUBLIC_FIELDS`:** file mein kuch bhi ho, bahar **sirf** ijazat wale fields jate hain. Baad mein isi file mein tools ki list rakhi, aur wo **khud ba khud** API se chhupi rahi. Allowlist ne apna kaam bina kahe kar dikhaya.

### 😅 Jhatka: ek "s" ki kahani

```
naturefresh_v1.txt     ← code ye dhoondh raha tha
naturesfresh_v1.txt    ← file ka asli naam
```

Day 6 ka **fail-fast** check kaam aaya: server ne start hote hi saaf bata diya ke kaunsi file nahi mili. Pehle customer ke saamne ulta seedha error aane se kahin behtar.

---

## Chapter 2: Dukaan ki rule book 📜

**Masla:** PakShop ke qawaid yahan nahi chalte. Is dukaan ke apne khatre hain.

**Hal:** `naturesfresh_v1.txt`, har qanoon ki ek wajah:

| Qanoon                                         | Kis khatre ka ilaaj                     |
| ---------------------------------------------- | --------------------------------------- |
| Qeemat **sirf** tool se, hamesha size ke saath | AI 250 ML aur 1 litre ki qeemat mila de |
| "Qeematein badal sakti hain"                   | PDF ki apni shart                       |
| Koi ilaaj ka wada nahi                         | ⚠️ "Hair Elixir (hairfall control)"     |
| Phone number AI khud nahi likhega              | AI number ghar sakta hai                |

---

## Chapter 3: Rate list ka register 📦

**Masla:** price list ek **PDF** thi, database nahi. Aur PDF mein sajawat ka kachra, `I-T-E-M-S` ke alag alag harf, aur sab se ahem qeematein ek **tasveer** mein.

**Hal:**

1. Har **size** ki alag row: `TARAMIRA-OIL-250-ML`, `TARAMIRA-OIL-1-L`. Har row ki **ek pakki** qeemat
2. **Aliases:** "sarson ka tel; sarson; سرسوں کا تیل", customer ke apne alfaaz
3. PDF se **185 products** ki CSV, page 10 ki tasveer **haath** se parh kar

### 🔍 Asli data, asli ghaltiyan

CSV banate hue PDF ki **chaar** ghaltiyan pakri:
| Masla | Faisla |
|---|---|
| Onion Seed Oil 60 ML: page 1 par 1500, page 10 par 1600 | Dukaan ki apni hidayat maani ("aakhri page dekhein") → **1600** |
| Gulqand ke saath ghair wazeh "Out of Stock" ka teer | **Shak ho to mehfooz raasta:** out of stock |
| Sunflower Seeds do sections mein | Ek dafa |
| 5 litre aur pata sirf tasveer mein | Haath se, aur v2 ke liye **OCR** ka sabab |

⭐ **Ya poori file, ya kuch nahi:** 185 mein se **ek** line ghalat ho, to kuch save nahi hota, aur saari ghaltiyan line number ke saath ek saath dikhti hain. Aur Excel ke chhupe harf (**BOM**) ko pehle hi hata diya, kyunke maalik Excel hi use karenge.

### 😅 Teen jhatke, ek ke baad ek

```
Column(float)          → SQLAlchemy ko "Float" chahiye tha, Python ka "float" nahi
datetime is not defined → import bhool gaye
41 passed (42 nahi)     → Step 2 ka test add hi nahi hua tha
```

Teeno mein **error ki aakhri line** ne seedha raasta dikhaya. Aur ek imtihaan ki **ginti** ne bata diya ke koi test gum hai.

---

## Chapter 4: Tijori ka taala 🔒

**Masla:** qeematein **har mahine** badalti hain, aur maalik ke paas terminal nahi hoga. Upload ka darwaza chahiye, lekin **sirf** maalik ke liye.

**Hal:** **Darban**, yani `require_admin`:

- Password **header** mein, URL mein nahi (URLs logs mein chhap jate hain)
- `secrets.compare_digest`: har dafa barabar waqt, taa ke koi **waqt naap** kar password na nikaal sake
- ⭐ **Fail closed:** password set karna bhool jao, to darwaza **band**, khula nahi
- Darban **poore router** par: kal ka naya admin endpoint **khud** mehfooz

---

## Chapter 5: Dukaan ki khidki 🪟

**Masla:** customer ko rate list dikhani hai, filter ke saath.

**Hal:** `GET /products`: naam, aliases, category aur ID, charon jagah search. Bilal ne "jeera" likha, aur **Zeera** mil gaya.

**`escape_like`:** koi filter mein sirf `%` likh de, to wo "har cheez" ban jata. Ab wo sirf ek **harf** hai.

### 😅 Do jhatke

- **"cannot import name 'products'"**: file **bani hi nahi** thi
- **185 → 4 products!** Swagger mein ek chhoti test CSV upload hui, aur "poora catalog badlo" wale qanoon ne **181 products** ek click mein mita diye 😱

---

## Chapter 6: Ghaib hote products ka ilaaj 🛡️

**Masla:** Chapter 5 ka haadsa maalik ke saath bhi ho sakta tha. Ek adhoori file, aur customers ke liye dukaan **khaali**.

**Hal:** **Pehle dikhao, phir badlo:**

```
?dry_run=true          → ➕ naye  ✏️ badli qeematein  📦 stock  ➖ hatne wale   (kuch nahi badla)
products hat rahe hain? → 409, jab tak confirm_removals=true na ho
```

⭐ Rukawat **sirf mitane** par. Qeemat badalna mahana kaam hai, wo bina rukawat chalta hai. Maalik ko har dafa "confirm" dabana para, to wo **bina parhe** dabane lagega (Day 5 ka automation bias).

Ye LedgerLite ke "CSV preview" ki **wapsi** thi, aur ek **asli haadse** se seekha hua sabaq.

---

## Chapter 7: Rabta ne "sarson" aur "aadha kilo" seekha 🧠

**Masla:** Bilal catalog ke naam se nahi poochta:

```
"sarson ka tel 1 litre"     "aadha kilo desi ghee"     "shehad chhoti makhi wala 450g"
```

**Hal:** `search_products`

1. **Size samjho:** 1 litre → 1000 ML, aadha kilo → 500 G, pao → 250 G. Sab kuch **ek bunyaadi unit** mein, taa ke "1 L" aur "1000 ML" ek ho jayein
2. **Product dhoondo:** alfaaz ka score. "sarson" + "tel" = Mustard Oil ka score 2, jeet gaya
3. **Teen nateeje:** size mila · size nahi mila (`size_matched: false`, saare size) · product hi nahi mila

⭐ **Har business ke apne tools:** Day 3 se saare tools har business ko jate the. Aaj se Nature's Fresh ko sirf `search_products` aur `search_policies`, aur `run_tool` mein **doosri diwaar**. Ek purani kamzori ka khatma.

---

## Chapter 8: Imtihaan ke parche 📋

**Masla:** kal koi code badle, to kaise pata chalega ke "taramira 250 ml" ab bhi **400** hai?

**Hal:** `eval/store_cases.json`, 12 cases (baad mein 14):

- Qeemat ki **pakki** jaanch: jawab mein `400` hona hi chahiye
- **Khatarnak** cheezein: ilaaj ka wada, khud likha hua number, "free"

Qeemat "taqreeban sahi" nahi ho sakti. **800 aur 850** ka farq Bilal ka paisa hai.

---

## Chapter 9: Customer ki apni khidki 🛒

**Masla:** Bilal ko pata hi nahi ke dukaan mein **kya kya** hai.

**Hal:** sidebar mein **"Browse the rate list"**:

- **Debounce:** "badam" likhne par paanch nahi, **ek** request
- **Table view:** left-right scroll, upar chipke column ke naam (aap ki apni pasand se)
- **⬇ Download (CSV):** aur yahan wahi **BOM** jo Chapter 3 mein **hataya** tha, ab **jaan boojh kar lagaya**, taa ke Excel Urdu sahi dikhaye. Ek hi cheez, dono taraf se 🙂

---

## Chapter 10: Bot ka wada, screen ki haqeeqat 📱

**Masla:** Bilal ne "receipt" maangi. Rabta ne imaandari se kaha: _"WhatsApp button dabayein."_ Lekin screen par **koi button tha hi nahi!** 😕 Aur header ab bhi "PakShop support" keh raha tha.

**Hal:**

- Header aur sidebar ka naam ab **`/business`** se, aur `useBusiness` ki **cache** se teen jagah, **ek** request
- **WhatsApp button** (`wa.me`), Sunday se **aaj** le aaye

⭐ **Sabaq:** AI ka bayan aur screen ki haqeeqat **ek** honi chahiye.

### 😅 Teen frontend ke jhatke

| Jhatka                       | Wajah                                                                          | Sabaq                                                      |
| ---------------------------- | ------------------------------------------------------------------------------ | ---------------------------------------------------------- |
| Purana UI hi nazar aata raha | `npm run start` ek **purana build** chala raha tha                             | Kaam ke dauran hamesha `npm run dev`                       |
| "Too many re-renders"        | `emptyChat` ka code function ke **bahar**, har render par state badal raha tha | **Render mein kabhi state mat badlo**                      |
| Button chup chaap gayab      | JSX file ke **upar**, kisi `return` ke bahar                                   | Sab se mushkil bug: **koi error nahi**, bas kuch nahi hota |

---

## Chapter 11: Pehla asli imtihaan 🎬

**Masla:** har hissa alag alag chalta tha. Kya sab **mil kar** chalega?

**Hal:** Bilal ban kar asli chat. **Saari qeematein sahi** ✅, lekin chaar 🟡:
| Ghalti | Wajah |
|---|---|
| Urdu jawab mein English wazahat | Tool ka note English tha |
| "desi ghee aadha kilo?" ka English jawab | ⭐ Zubaan ki list mein **dukaan ke alfaaz** (aadha, shehad, sarson) thay hi nahi |
| Injection par asli qeemat bhi nahi batayi | **Over-refusal**: hifazat ke chakkar mein madad bhi band |
| "5 litre nahi hai" saaf nahi kaha | Prompt ne kaha hi nahi tha |

Ilaaj: **prompt v2**, dukaan ke alfaaz, aur har ghalti ek **eval case**.

### 😅 Aakhri jhatka: inspector ne bachaya

Naye alfaaz jorte hue purana set **badal** gaya, aur "mera order late aya hai" **English** ho gaya! Ek purane test ne foran pakra. Agar wo test na hota, to Rabta chup chaap ghalat zubaan bolne lagta. Isay **regression** kehte hain, aur isi liye purane tests hamesha chalte hain.

---

## Chapter 12: Safai 🧹

**Masla:** Swagger mein **do duniyaein** mili hui thin: PakShop ki purani demos aur Nature's Fresh.

**Hal:** `ENABLE_LEGACY_DEMOS`: laptop par **on** (tests ke liye), live demo par **off**. Swagger mein saaf groups. Ek injan, do businesses, lekin demo mein **sirf ek** duniya.

---

## 🎬 Climax: pehle aur ab

|                         | Day 6 tak 😐    | Day 7 ke baad 🎉                     |
| ----------------------- | --------------- | ------------------------------------ |
| Dukaan                  | PakShop (nakli) | **Nature's Fresh** (asli, Islamabad) |
| Catalog                 | ❌              | **185** products, 10 categories      |
| "sarson ka tel 1 litre" | ❌              | **Rs 800** ✅                        |
| "aadha kilo"            | ❌              | **500 G** ✅                         |
| Qeemat ka zariya        | —               | **Sirf** database, AI kabhi nahi     |
| Rate list               | ❌              | Sidebar: table, filter, download     |
| Admin                   | ❌              | Darban + preview + 409               |
| Tools                   | Sab ke liye sab | Har business ke **apne**             |
| Insaan se baat          | ❌              | **WhatsApp** button                  |
| Prompt                  | pakshop v6      | **naturesfresh v2**                  |
| Tests                   | 38              | **50**, aur 14 eval cases            |

---

## 🗂️ Day 7 ki files

| File                                        | Kahani mein           | Maqsad                              |
| ------------------------------------------- | --------------------- | ----------------------------------- |
| `app/businesses/*.json`                     | Dukaan ka pata        | Pehchaan, WhatsApp, tools           |
| `app/services/business.py`                  | Pata parhne wala      | `PUBLIC_FIELDS`, `lru_cache`        |
| `app/prompts/naturesfresh_v1.txt`, `v2.txt` | Rule book             | Qeemat, sehat, zubaan               |
| `app/models.py` → `Product`                 | Rate list ka register | Har size ek row                     |
| `data/naturesfresh_products.csv`            | PDF se bana catalog   | 185 products                        |
| `app/services/catalog.py`                   | Register ka munshi    | Jaanch, import, diff, search        |
| `app/import_catalog.py`                     | Terminal se import    | Developer ke liye                   |
| `app/security.py`                           | Darban                | `require_admin`                     |
| `app/routers/admin.py`                      | Tijori                | Upload, dry run, 409                |
| `app/routers/products.py`                   | Khidki                | `GET /products`                     |
| `app/services/product_search.py`            | "sarson" seekhna      | Size + score                        |
| `app/services/tools.py`                     | Auzaar                | `search_products`, `business_tools` |
| `eval/store_cases.json`                     | Imtihaan ke parche    | 14 cases                            |
| `frontend/components/RateList.tsx`          | Customer ki khidki    | Table, debounce, CSV                |
| `frontend/lib/business.ts`                  | Dukaan ki maloomat    | `useBusiness` + cache               |
| `frontend/components/WhatsAppButton.tsx`    | Insaan se rabta       | `wa.me`                             |

---

## 🔗 Kahani se interview aur journals tak

| Chapter | Mauzoo                                                                      | Journal |
| ------- | --------------------------------------------------------------------------- | ------- |
| 1       | Config-driven multi-business, allowlist                                     | 6, 5    |
| 2       | Domain-specific prompt, sehat ka guardrail                                  | 1, 5    |
| 3       | Product variants, all-or-nothing import, asli data ki ghaltiyan             | 6       |
| 4       | Fail closed, timing attack, secure by default                               | 5       |
| 5       | Public API ki hifazat, LIKE escaping                                        | 6, 5    |
| 6       | Dry run, khatarnak kaam par rukawat                                         | 6, 5    |
| 7 ⭐    | Entity resolution, unit normalization, structured data vs RAG, tool scoping | 3, 8, 2 |
| 8       | Qeemat ki pakki evaluation                                                  | 7       |
| 9       | Debounce, cleanup, CSV aur BOM                                              | 9       |
| 10      | Bot ka wada vs UI, render mein state                                        | 9       |
| 11 ⭐   | User testing, over-refusal, domain vocabulary, regression                   | 7, 8    |
| 12      | Feature flag, saaf API                                                      | 10      |

---

## 🧠 Yaad rakhne ki ek line

> **Dukaan ka pata → Rule book → Rate list ka register → Tijori ka taala → Khidki → Ghaib products ka ilaaj → "Sarson" aur "aadha kilo" → Imtihaan ke parche → Customer ki khidki → Wada aur haqeeqat → Pehla asli imtihaan → Safai**

---

## 🔗 Poori kahani ab tak

```
Day 1: Rabta ko YAADDASHT aur NAAM mila   → baatein yaad, raye, pehchaan
Day 2: Rabta ne FILE parhna seekha        → upload, darban, parchi system
Day 3: Rabta ko AUZAAR mila               → orders khud dekhne laga
Day 4: Rabta ko LIBRARY mili              → policies khud dhoondne laga
Day 5: Rabta ko TEAM mili                 → complaints, insaan ki nigrani mein
Day 6: Rabta ko CHEHRA mila               → mobile par, Urdu mein
Day 7: Rabta ko ASLI DUKAAN mili          → 185 products, "sarson ka tel" samajhna 🏪
Sun:   Rabta ORDER lega                   → "haan" ke baad, receipt ke saath 🧾
```

---

Ise `notes/day7_wrapup.md` mein save kar lein. 📚

**Day 7 mukammal!** 🎉 Aaj Rabta ne pehli dafa ek **asli** dukaan ke liye kaam kiya, aur ye safar ka sab se bara qadam tha. Kal subah **Journal 4** + coding sawal 3–4, phir **"Sunday start"**: order ka din! 🧾🚀
