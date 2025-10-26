import json

# Read the file
with open('fixtures/inbox.spiderman.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Remove thread_ext_id from threads and messages
for thread in data:
    # Remove from thread level
    if 'thread_ext_id' in thread:
        del thread['thread_ext_id']
    
    # Remove from each message
    for message in thread['messages']:
        if 'thread_ext_id' in message:
            del message['thread_ext_id']

# Write back
with open('fixtures/inbox.spiderman.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)

print("Fixed! Removed all thread_ext_id fields")
