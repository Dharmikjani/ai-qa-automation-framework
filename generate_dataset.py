import os, json, random, csv

def generate_questions():
    docs_dir = 'WEB_JSON_DOCUMENT'
    files = [os.path.join(docs_dir, f) for f in os.listdir(docs_dir) if f.endswith('.json')]
    random.seed(42)
    random.shuffle(files)
    
    dataset = []
    for f in files:
        try:
            with open(f, 'r', encoding='utf-8') as file:
                data = json.load(file)
                faqs = data.get('faq', [])
                if faqs:
                    faq = random.choice(faqs)
                    dataset.append({'question': faq['question'], 'ground_truth': faq['answer']})
                    if len(dataset) >= 20:
                        break
        except Exception as e:
            print(f"Error reading {f}: {e}")
            pass

    with open('ragas_test_dataset.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['question', 'ground_truth'])
        writer.writeheader()
        writer.writerows(dataset)
    
    print(f"Generated {len(dataset)} questions in ragas_test_dataset.csv!")

if __name__ == '__main__':
    generate_questions()
