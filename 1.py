from collections import Counter

tasks = [
    {"status": True, "content": "This is a subnet task"},
    {"status": False, "content": "This is a false task"},

    ]

counts = Counter(task["status"] for task in tasks)
print(counts["todo"])
