import hashlib
import datetime
import json
import os
import bcrypt


#  USER AUTHENTICATION

USERS_FILE = "users.json"


def load_users():
    """Load all registered users from users.json."""
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)


def save_users(users):
    """Save users dict to users.json."""
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=4)


def register_user():
    """Register a new user with a hashed password."""
    print("\n--- Register ---")
    users = load_users()

    username = input("Choose a username: ").strip()
    if not username:
        print("Username cannot be empty.")
        return None

    if username in users:
        print("Username already exists. Please log in.")
        return None

    password = input("Choose a password: ").strip()
    if len(password) < 6:
        print("Password must be at least 6 characters.")
        return None

    # Hash the password with bcrypt
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())

    # Store as a decoded string so it's JSON serializable
    users[username] = hashed.decode()
    save_users(users)

    print(f"✅ Account created for '{username}'! Please log in.")
    return None


def login_user():
    """Verify credentials and return username if successful."""
    print("\n--- Login ---")
    users = load_users()

    username = input("Username: ").strip()
    if username not in users:
        print("❌ Username not found. Please register first.")
        return None

    password = input("Password: ").strip()

    # Check password against stored hash
    stored_hash = users[username].encode()
    if bcrypt.checkpw(password.encode(), stored_hash):
        print(f"✅ Welcome back, {username}!")
        return username
    else:
        print("❌ Incorrect password. Try again.")
        return None


# ─────────────────────────────────────────────
#  BLOCKCHAIN
# ─────────────────────────────────────────────

BLOCKCHAIN_FILE = "blockchain.json"


class Block:
    def __init__(self, index, timestamp, data, previous_hash):
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        block_string = f"{self.index}{self.timestamp}{json.dumps(self.data)}{self.previous_hash}"
        return hashlib.sha256(block_string.encode()).hexdigest()


def create_genesis_block():
    return Block(0, str(datetime.datetime.now()), "Genesis Block", "0")


class Blockchain:
    def __init__(self):
        self.chain = self.load_from_file()

    def get_latest_block(self):
        return self.chain[-1]

    def add_block(self, data):
        previous_block = self.get_latest_block()
        new_block = Block(
            len(self.chain),
            str(datetime.datetime.now()),
            data,
            previous_block.hash
        )
        self.chain.append(new_block)

    def is_chain_valid(self):
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            if current_block.hash != current_block.calculate_hash():
                return False
            if current_block.previous_hash != previous_block.hash:
                return False
        return True

    def get_user_balance(self, username):
        balance = 0.0
        for block in self.chain:
            if isinstance(block.data, dict) and block.data.get("user") == username:
                if block.data["transaction_type"].lower() == "deposit":
                    balance += block.data["amount"]
                elif block.data["transaction_type"].lower() == "withdraw":
                    balance -= block.data["amount"]
        return balance

    def save_to_file(self, filename=BLOCKCHAIN_FILE):
        chain_data = []
        for block in self.chain:
            chain_data.append({
                "index": block.index,
                "timestamp": block.timestamp,
                "data": block.data,
                "previous_hash": block.previous_hash,
                "hash": block.hash
            })
        with open(filename, "w") as f:
            json.dump(chain_data, f, indent=4)
        print(f"Blockchain saved to '{filename}'.")

    def load_from_file(self, filename=BLOCKCHAIN_FILE):
        """Load blockchain from JSON file, or start fresh."""
        if not os.path.exists(filename):
            return [create_genesis_block()]
        try:
            with open(filename, "r") as f:
                chain_data = json.load(f)
            chain = []
            for b in chain_data:
                block = Block(b["index"], b["timestamp"], b["data"], b["previous_hash"])
                block.hash = b["hash"]   # restore saved hash as-is
                chain.append(block)
            print("✅ Blockchain loaded from file.")
            return chain
        except (json.JSONDecodeError, KeyError):
            print("⚠️  Blockchain file corrupted. Starting fresh.")
            return [create_genesis_block()]


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────

def banking_menu(bank_chain, logged_in_user):
    """Show banking options to the logged-in user."""
    while True:
        print(f"\n{'=' * 50}")
        print(f"  Logged in as: {logged_in_user}")
        print(f"{'=' * 50}")
        print("1. Add a Transaction")
        print("2. View Blockchain")
        print("3. Validate Blockchain")
        print("4. Check My Balance")
        print("5. Save Blockchain to File")
        print("6. Logout")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            transaction_type = input("Transaction type (Deposit/Withdraw): ").strip().lower()
            if transaction_type not in ("deposit", "withdraw"):
                print("Invalid type! Please enter 'Deposit' or 'Withdraw'.")
                continue

            while True:
                try:
                    amount = float(input("Enter amount: "))
                    if amount <= 0:
                        print("Amount must be greater than zero.")
                    else:
                        break
                except ValueError:
                    print("Invalid amount! Please enter a numeric value.")

            if transaction_type == "withdraw":
                current_balance = bank_chain.get_user_balance(logged_in_user)
                if amount > current_balance:
                    print(f"❌ Insufficient balance! Current balance: ₹{current_balance:.2f}")
                    continue

            data = {
                "user": logged_in_user,
                "transaction_type": transaction_type,
                "amount": amount
            }
            bank_chain.add_block(data)
            bank_chain.save_to_file()   # auto-save after every transaction
            print(f"✅ Transaction recorded! New balance: ₹{bank_chain.get_user_balance(logged_in_user):.2f}")

        elif choice == "2":
            print("\n" + "=" * 50)
            print("         BLOCKCHAIN RECORDS")
            print("=" * 50)
            for block in bank_chain.chain:
                print(f"\n  Index         : {block.index}")
                print(f"  Timestamp     : {block.timestamp}")
                print(f"  Data          : {block.data}")
                print(f"  Hash          : {block.hash}")
                print(f"  Previous Hash : {block.previous_hash}")
                print("  " + "-" * 46)

        elif choice == "3":
            if bank_chain.is_chain_valid():
                print("✅ Blockchain is VALID — all records are intact!")
            else:
                print("❌ Blockchain is INVALID — tampering detected!")

        elif choice == "4":
            balance = bank_chain.get_user_balance(logged_in_user)
            print(f"💰 Balance for '{logged_in_user}': ₹{balance:.2f}")

        elif choice == "5":
            bank_chain.save_to_file()

        elif choice == "6":
            print(f"👋 Logged out. Goodbye, {logged_in_user}!")
            break

        else:
            print("Invalid choice! Please enter a number between 1 and 6.")


def main():
    print("=" * 50)
    print("   Welcome to SecureBank Blockchain System!")
    print("=" * 50)

    bank_chain = Blockchain()

    while True:
        print("\n1. Register")
        print("2. Login")
        print("3. Exit")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            register_user()

        elif choice == "2":
            logged_in_user = login_user()
            if logged_in_user:
                banking_menu(bank_chain, logged_in_user)

        elif choice == "3":
            print("\nThank you for using SecureBank. Goodbye!")
            break

        else:
            print("Invalid choice! Please enter 1, 2, or 3.")


if __name__ == "__main__":
    main()