from app.services.rag import cosine_similarity, embed_texts

question = "warranty kitni hai?"

candidates = [
    "Warranty Policy > Electronics warranty\nElectronics such as keyboards, chargers, "
    "headphones and laptop stands come with a 6-month PakShop warranty from the delivery date.",
    "Payment Methods > Mobile wallets\nPayments through JazzCash and Easypaisa are accepted.",
    "Shipping and Delivery > Delivery charges\nStandard delivery costs PKR 250. "
    "Delivery is free on orders above PKR 5,000.",
]

vectors = embed_texts([question] + candidates)
question_vector = vectors[0]

print(f"Embedding length: {len(question_vector)}")
print(f"First 5 numbers: {question_vector[:5]}")
print()

for text, vector in zip(candidates, vectors[1:]):
    score = cosine_similarity(question_vector, vector)
    heading = text.split("\n")[0]
    print(f"{score:.3f}  {heading}")
