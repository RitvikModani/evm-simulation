from dataclasses import dataclass


@dataclass
class Candidate:
    name: str
    party: str
    votes: int = 0


class BallotUnit:
    def __init__(self, candidates):
        self.candidates = candidates
        self.locked = True

    def unlock(self):
        self.locked = False

    def cast_vote(self, choice):
        """Attempt to record a vote. Returns (success, message)."""
        if self.locked:
            return False, "Ballot Unit is LOCKED. Ask the presiding officer to press 'Ballot'."

        try:
            index = int(choice) - 1
        except (TypeError, ValueError):
            return False, "Invalid entry. Please press a valid candidate number."

        if index < 0 or index >= len(self.candidates):
            return False, "Invalid candidate number. Please try again."

        self.candidates[index].votes += 1
        self.locked = True
        return True, f"*beep* - vote recorded for {self.candidates[index].name}"


class ControlUnit:
    def __init__(self):
        self.candidates = []
        self.ballot_unit = None
        self.polling_open = True
        self.total_votes = 0

    def add_candidate(self, name, party):
        name = name.strip()
        if not name:
            raise ValueError("Candidate name cannot be empty.")
        if len(self.candidates) >= 8:
            raise ValueError("Cannot register more than 8 candidates.")
        self.candidates.append(Candidate(name, party.strip()))

    def finalize_candidates(self):
        """Locks in the candidate list, appends NOTA, and wires up the Ballot Unit.

        Returns (success, message).
        """
        if len(self.candidates) < 2:
            return False, "Cannot proceed with fewer than 2 candidates."
        if self.ballot_unit is not None:
            return False, "Candidates are already finalized."

        self.candidates.append(Candidate("NOTA", "None of the Above"))
        self.ballot_unit = BallotUnit(self.candidates)
        return True, "Candidates registered (NOTA added automatically)."

    def press_ballot_button(self):
        """Officer unlocks the Ballot Unit for the next voter. Returns (success, message)."""
        if not self.polling_open:
            return False, "Polling is CLOSED. Cannot cast more votes."
        self.ballot_unit.unlock()
        return True, "Ballot Unit UNLOCKED. Voter may now vote."

    def cast_vote(self, choice):
        """Delegates to the Ballot Unit and keeps the running tally in sync."""
        success, message = self.ballot_unit.cast_vote(choice)
        if success:
            self.total_votes += 1
        return success, message

    def close_poll(self):
        if not self.polling_open:
            return False, "Polling is already closed."
        self.polling_open = False
        return True, "Polling CLOSED. No more votes can be cast."

    def get_results(self):
        """Returns (success, message, ranked_candidates). message is set only on failure."""
        if self.polling_open:
            return False, "Cannot show results. Please close polling first.", None
        ranked = sorted(self.candidates, key=lambda c: c.votes, reverse=True)
        return True, None, ranked

    @staticmethod
    def winner_summary(ranked):
        top_votes = ranked[0].votes
        winners = [c for c in ranked if c.votes == top_votes]

        if top_votes == 0:
            return "No votes were cast. No winner."
        elif len(winners) > 1:
            names = ", ".join(w.name for w in winners)
            return f"TIE between: {names} (each with {top_votes} votes)."
        else:
            return f"WINNER: {winners[0].name} ({winners[0].party}) with {top_votes} votes."


def setup_candidates_cli(control):
    while True:
        try:
            count = int(input("Enter number of candidates (2-8): "))
        except ValueError:
            print("Please enter a valid number.")
            continue
        if count < 2 or count > 8:
            print("Number of candidates must be between 2 and 8.")
            continue
        break

    for i in range(count):
        name = input(f"Enter name of candidate {i + 1}: ").strip()
        while not name:
            name = input("Name cannot be empty. Enter candidate name: ").strip()
        party = input(f"Enter party/symbol of candidate {i + 1}: ").strip()
        control.add_candidate(name, party)

    success, message = control.finalize_candidates()
    if not success:
        print(message)
        return

    print(f"\n{message}")
    for i, c in enumerate(control.candidates):
        print(f"  {i + 1}. {c.name} ({c.party})")


def press_ballot_button_cli(control):
    success, message = control.press_ballot_button()
    print(message if not success else "")
    if not success:
        return

    print(f"\n{message}")
    print("Candidates:")
    for i, c in enumerate(control.candidates):
        print(f"  {i + 1}. {c.name} ({c.party})")

    while True:
        choice = input("Voter, press your candidate number: ").strip()
        success, message = control.cast_vote(choice)
        print(message)
        if success:
            print(f"Total votes cast so far: {control.total_votes}")
            break


def show_results_cli(control):
    success, message, ranked = control.get_results()
    if not success:
        print(message)
        return

    print("\n===== RESULTS =====")
    for c in ranked:
        print(f"  {c.name} ({c.party}): {c.votes} votes")
    print(f"Total votes cast: {control.total_votes}")
    print(control.winner_summary(ranked))
    print("===================")


def main():
    print("=" * 40)
    print("   ELECTION COMMISSION OF INDIA")
    print("        EVM - CONTROL UNIT")
    print("=" * 40)

    control = ControlUnit()
    setup_candidates_cli(control)
    if control.ballot_unit is None:
        return

    while True:
        print("\n--- CONTROL UNIT MENU ---")
        print("1. Ballot   (cast next vote)")
        print("2. Close Poll")
        print("3. Result")
        print("4. Power Off")

        try:
            option = int(input("Officer, select an option: "))
        except ValueError:
            print("Invalid option. Please enter a number (1-4).")
            continue

        if option == 1:
            press_ballot_button_cli(control)
        elif option == 2:
            _, message = control.close_poll()
            print(message)
        elif option == 3:
            show_results_cli(control)
        elif option == 4:
            print("\nEVM powering off. Goodbye.")
            break
        else:
            print("Invalid option. Please choose 1-4.")


if __name__ == "__main__":
    main()
