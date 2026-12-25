📖 Day 1 wrap-up: "Rabta ko Yaaddasht aur Naam Mila"

Kirdaar:

Rabta: hamara bot, jo abhi bilkul bachcha hai 👶
Ahmed: customer
PakShop ke maalik
Robot inspector: pytest 🤖
Chapter 0: Shuruaat 🕰️

Day 1 se pehle hamare paas ek seedha sa chatbot tha: sawal bhejo, AI jawab de. Lekin us mein bari kamiyan thin:

Ahmed ne kaha "Mera naam Ahmed hai", aur agle hi sawal par bot bhool gaya
Koi ghalat ya khaali message bhejta, to bot ulajh jata
Purani baatein na dekh sakte the, na mita sakte the
Customer ki raye lene ka koi tareeqa nahi
Aur bot ki koi pehchaan nahi thi: na naam, na kaunsi dukaan

Day 1 ka kaam tha is bachche ko yaaddasht, tameez aur naam dena. 👇

Chapter 1: Ghar ka naqsha 🏠

Masla: saara code ek jagah ho to kuch dhoondna mushkil.
Hal: har kaam ka apna kamra:

app/
├── main.py ← ghar ka main darwaza (FastAPI app)
├── routers/ ← receptionist: kaun sa URL kahan jaye
├── services/ ← dimaagh: AI aur logic
├── models.py ← database ki tables
├── schemas.py ← darwaze ke forms (Pydantic)
└── database.py ← database se rabta

Is ko separation of concerns kehte hain: har hissa ek kaam karta hai.

Chapter 2: Darwaze ka form 📝

Masla: koi bhi kuch bhi bhej sakta tha: khaali message, ya 10,000 alfaaz ka message.
Hal: schemas.py → ChatRequest

python
session_id: 1 se 100 characters
message: 1 se 1000 characters

Ghalat form aaya, to FastAPI khud 422 de kar wapis bhej deta hai, aur AI tak baat pohanchti hi nahi. Isay validation kehte hain, aur ye muft hai, kyunke AI ka koi paisa nahi laga.

Chapter 3: Baatein likhne ka register 📒

Masla: baat-cheet kahin save hi nahi hoti thi.
Hal: models.py → Conversation (session_id, message, response, created_at) aur database.py → SQLite.

Aur ek chalaak cheez, dependency injection:

python
def get_db():
db = SessionLocal()
try:
yield db ← endpoint ko session do
finally:
db.close() ← kaam khatam, session lazmi band

Endpoint ko khud database kholna nahi parta. FastAPI khud de deta hai (Depends(get_db)), aur kaam ke baad khud band karta hai.

Chapter 4: Yaaddasht 🧠

Masla: AI stateless hai, har sawal par sab kuch bhool jata hai.
Hal: har sawal se pehle register se aakhri 5 baatein nikalo, aur AI ko saath bhejo.

"Mera naam Ahmed hai" → register mein
"Mera naam kya hai?" → pichli 5 baatein + naya sawal → AI: "Ahmed!" ✅

Isay sliding window kehte hain. Aur kamaal ye ke server restart hone ke baad bhi Ahmed yaad raha, kyunke baatein database mein thin, memory mein nahi.

⭐ Sabaq: database mein save karna aur AI ko yaad dilana do alag kaam hain.

Chapter 5: Register ki dekh bhaal 🗂️

Hal: routers/history.py

GET /history/{session_id}: kisi ki saari baatein dekhna
DELETE /history/{session_id}: baatein mitana, aur kuch na ho to 404

Ye CRUD hai: Create (chat), Read (history), Update (rating, agle chapter mein), Delete.

Session isolation ka test bhi: user001 ki baatein user002 ko nazar na aayein.

Chapter 6: Customer ki raye ⭐

Masla: bot achha jawab de raha hai ya nahi, ye pata hi nahi chalta.
Hal: Conversation mein naya column rating, aur PATCH /conversations/{id}/rating (1 se 5, warna 422).

😅 Jhatka: naya column, purani table

create_all sirf nayi tables banata hai. Purani table mein naya column nahi jorta! Is liye haath se:

sql
ALTER TABLE conversations ADD COLUMN rating INTEGER;

Isay migration kehte hain. Asli projects mein ye kaam Alembic jaise tools karte hain, aur Day 8 par PostgreSQL ke saath isi ki zaroorat paregi.

Chapter 7: Naya naam, nayi pehchaan 🏷️

Masla: bot ka koi naam aur koi dukaan nahi thi.
Hal: Rabta AI (رابطہ, yani "connection"), ek multi-business support platform.

.env: BUSINESS_NAME=pakshop
PROMPT_VERSION=v1
↓
prompts/pakshop_v1.txt ← PakShop ki rule book
prompts/clinic_v1.txt ← clinic ki rule book

Naya business = nayi text file, code wahi.

⚠️ Prompt aur .env server start hote waqt parhe jate hain. Tabdeeli ke baad restart zaroori hai, aur --reload sirf .py files dekhta hai.

Chapter 8: Chaabi ki hifazat 🔑

Masla: AI ki API key code mein likhi ho, to GitHub par sab dekh lenge, aur hamare paise kharch kar denge.
Hal: key .env mein, aur .env ko .gitignore mein.

😅 Jhatka: "Missing credentials"

.env ka naam ya jagah ghalat thi, aur code ko key mili hi nahi. Sabaq: error ki aakhri line parho, wahi asal wajah batati hai.

Chapter 9: Robot inspector 🤖

Masla: har dafa haath se Swagger mein check karna thaka dene wala, aur kuch toote to pata nahi chalta.
Hal: tests/test_api.py

Test database: asli chatbot.db ko kabhi haath nahi lagta
Dependency override: get_db ki jagah test ka database
Mock: asli AI ki jagah nakli jawab ("Mock chatbot response"), jo tez, muft aur har dafa ek jaisa

Tests: health, chat save hona, session isolation, khaali message (422), delete, ghalat rating (422).

😅 Do aur jhatke
"collected 0 items": test file khaali thi. Poori file dobara likhi, aur tests nazar aaye
Circular import: main.py ka code ghalti se services/chatbot.py mein chala gaya tha, aur files ek doosre ko gol chakkar mein import kar rahi thin. Har file mein sirf us ka apna kaam ho
🎬 Climax: pehle aur ab
Pehle 😐 Day 1 ke baad 🎉
Naam yaad? ❌ ✅ Restart ke baad bhi
Khaali message Ulajh jata 422, AI tak jata hi nahi
Purani baatein ❌ Dekhna aur mitana
Customer ki raye ❌ 1 se 5 rating
Pehchaan Koi nahi Rabta AI, PakShop aur clinic ke prompts
API key Khatre mein .env + .gitignore
Jaanch Haath se Robot inspector (pytest)
🗂️ Day 1 ki files
File Kahani mein Maqsad
app/main.py Main darwaza FastAPI app, routers jorna
app/database.py Register se rabta Engine, SessionLocal, get_db
app/models.py → Conversation Register Baatein + rating
app/schemas.py Darwaze ke forms ChatRequest, ChatResponse, RatingRequest
app/routers/chat.py Receptionist POST /chat
app/routers/history.py Register ki dekh bhaal History, delete, rating
app/services/chatbot.py Dimaagh AI call, prompt load karna
app/prompts/\*\_v1.txt Rule books PakShop aur clinic
.env, .gitignore Chaabi ki hifazat Secrets bahar, GitHub se door
tests/test_api.py Robot inspector Test DB, override, mock
🔗 Kahani se interview ke mauzoo
Chapter Day 1 ke sawalon ke mauzoo
1 FastAPI, routers, separation of concerns
2 Pydantic, validation, 422
3 SQLAlchemy ORM, dependency injection, yield session
4 Stateless LLM, memory, sliding window
5 CRUD, REST, 404, session isolation
6 Migration, create_all ki had
7 System prompt, prompt versioning, startup vs request time
8 API key security, .env, .gitignore
9 pytest, fixtures, mocks, dependency override
🧠 Yaad rakhne ki ek line

Ghar ka naqsha → Darwaze ka form → Register → Yaaddasht → Dekh bhaal → Raye → Naya naam → Chaabi → Inspector
