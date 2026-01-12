from enum import Enum
import math
import random
import csv

NUM_OF_RUNS = 1000
FIN_EXPECTED_BUFF = 6
DEBUG = True

def log(msg, depth=0):
    if DEBUG:
        print("  " * depth + msg)


class CARDS(Enum):
    DRAGON_LORD = 1
    JUBILEE = 2
    ABS_MAN = 3
    ODIN = 4
    GRANDMASTER = 5
    IRON_LAD = 6
    FIN = 7
    TRIBUNAL = 8
    INFINAUT = 9
    GIGANTO = 10
    IRON_MAN = 11
    SKAAR = 12
    ZOLA = 13
    HULK = 14
    WH = 15

powers = {
    CARDS.DRAGON_LORD: 5,
    CARDS.JUBILEE: 1,
    CARDS.ABS_MAN: 5,
    CARDS.ODIN: 9,
    CARDS.GRANDMASTER: 3,
    CARDS.IRON_LAD: 6,
    CARDS.FIN: 12,
    CARDS.TRIBUNAL: 9,
    CARDS.INFINAUT: 20,
    CARDS.GIGANTO: 16,
    CARDS.IRON_MAN: 0,
    CARDS.SKAAR: 12,
    CARDS.ZOLA: 0,
    CARDS.HULK: 14,
    CARDS.WH: 14
}

class board_state:
    def __init__(self):
        self.deck = [
            CARDS.DRAGON_LORD,
            CARDS.JUBILEE,
            CARDS.ABS_MAN,
            CARDS.ODIN,
            CARDS.GRANDMASTER,
         #   CARDS.IRON_LAD,
            CARDS.FIN,
         #   CARDS.TRIBUNAL,
            CARDS.INFINAUT,
            CARDS.GIGANTO,
         #   CARDS.IRON_MAN,
            CARDS.SKAAR,
            CARDS.ZOLA,
            CARDS.HULK,
            CARDS.WH
        ]
        random.shuffle(self.deck)
        self.hand = []

        self.locations = {
            "left": [],
            "middle": [],
            "right": []
        }

        self.last_played = None
        self.played_last_turn = False
        self.played_this_turn = False
        self.energy = 0

    def play_card(self, card, location, from_hand=True, depth=0):
        if len(self.locations[location]) >= 4:
            log(f"FAILED: {card.name} to {location} (location full)", depth)
            return False

        if from_hand:
            if card == CARDS.INFINAUT and self.played_last_turn:
                log(f"FAILED: INFINAUT blocked (played last turn)", depth)
                return False
            if card == CARDS.GIGANTO and location != "left":
                log(f"FAILED: GIGANTO must be left", depth)
                return False
            if card not in self.hand:
                log(f"FAILED: {card.name} not in hand", depth)
                return False

            self.hand.remove(card)

        log(f"PLAY: {card.name} → {location}", depth)

        body = Field_Card(self, card, powers[card])
        self.locations[location].append(body)
        body.reveal(location, depth + 1)
        return True



    def draw(self, times):
        for _ in range(times):
            if self.deck:
                c = self.deck.pop()
                self.hand.append(c)
                log(f"DRAW: {c.name}")

class Field_Card:
    def __init__(self, state, effect, power):
        self.state = state
        self.effect = effect
        self.power = power
        self.name = effect
        self.revealing = False

    def reveal(self, location, depth=0):
        s = self.state
        log(f"REVEAL: {self.name.name} (as {self.effect.name}) @ {location}", depth)
        match self.effect:
            case CARDS.DRAGON_LORD:
                if not s.hand:
                    log("Dragon Lord: no cards in hand", depth)
                    return
                c = random.choice(s.hand)
                log(f"Dragon Lord pulls {c.name}", depth)
                s.hand.remove(c)
                if not s.play_card(c, location, from_hand=False, depth=depth + 1):
                    s.hand.append(c)



            case CARDS.JUBILEE:
                if not s.deck:
                    log("Jubilee: deck empty", depth)
                    return
                c = s.deck.pop()
                log(f"Jubilee pulls {c.name}", depth)
                if not s.play_card(c, location, from_hand=False, depth=depth + 1):
                    s.deck.append(c)



            case CARDS.ABS_MAN:
                if s.last_played and s.last_played != CARDS.ABS_MAN:
                    log(f"Absorbing Man copies {s.last_played.name}", depth)
                    self.effect = s.last_played
                    self.reveal(location, depth + 1)


            case CARDS.ODIN:
                if(self.revealing): return
                log("Odin triggers other reveals", depth)
                self.revealing = True
                for other in s.locations[location]:
                    if other is self:
                        break
                    other.reveal(location, depth + 1)
                self.revealing = False


            case CARDS.GRANDMASTER:
                if location == "middle":
                    log("Grandmaster: already middle", depth)
                    return
                if len(s.locations["middle"]) == 4:
                    log("Grandmaster: middle full", depth)
                    return

                opts = [
                    x for x in s.locations[location]
                    if x is not self and x.effect not in
                    [CARDS.IRON_MAN, CARDS.SKAAR, CARDS.TRIBUNAL,
                    CARDS.INFINAUT, CARDS.GIGANTO]
                ]
                if not opts:
                    log("Grandmaster: no valid targets", depth)
                    return

                c = random.choice(opts)
                log(f"Grandmaster moves {c.name.name} to middle", depth)
                s.locations[location].remove(c)
                s.locations["middle"].append(c)
                c.reveal("middle", depth + 1)


            case CARDS.IRON_LAD:
                if not s.deck:
                    log("Iron Lad: deck empty", depth)
                    return
                copied = s.deck[-1]
                log(f"Iron Lad copies {copied.name}", depth)
                self.effect = copied
                self.reveal(location, depth + 1)


            case CARDS.FIN:
                self.power += FIN_EXPECTED_BUFF
                log(f"Fin gains +{FIN_EXPECTED_BUFF} power (now {self.power})", depth)
            

            case CARDS.ZOLA:
                targets = [c for c in s.locations[location] if c is not self]
                if not targets:
                    return

                target = targets[random.randrange(0,len(targets))]
                log(f"Zola destroys {target.name.name}: {location}", depth)

                # Remove target
                s.locations[location].remove(target)

                for loc in s.locations:
                    if loc == location:
                        continue
                    if len(s.locations[loc]) >= 4:
                        continue
                    log(f"Zola adds {target.name.name} to {loc}", depth)
                    copy = Field_Card(s, target.name, target.power)
                    s.locations[loc].append(copy)
                    copy.effect = target.effect
                    copy.revealing = False
                    copy.reveal(loc, depth=depth+1)





FIELDNAMES = (
    ["run", "total_power", "left_power", "middle_power", "right_power", "second_highest_power"]
    + [f"played_{c.name}" for c in CARDS]
    + [f"loc_power_{c.name}" for c in CARDS]
     + ["abs_man_copied", "iron_lad_copied"]
)

with open("snap_sim_results.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
    writer.writeheader()

    for test in range(NUM_OF_RUNS):
        curr_state = board_state()

        def try_play_card(state: board_state):
            def empty_locs(prefer_not_middle=True):
                locs = [l for l in state.locations if len(state.locations[l]) == 0]
                if prefer_not_middle and "middle" in locs and len(locs) > 1:
                    locs.remove("middle")
                return locs

            def cost(card):
                if card == CARDS.SKAAR:
                    bigs = sum(
                        1 for loc in state.locations.values()
                        for c in loc if c.power >= 10
                    )
                    return max(0, 7 - 2 * bigs)
                return {
                    CARDS.GRANDMASTER: 2,
                    CARDS.JUBILEE: 4,
                    CARDS.ABS_MAN: 4,
                    CARDS.IRON_LAD: 4,   # if still present
                    CARDS.DRAGON_LORD: 5,
                    CARDS.IRON_MAN: 5,
                    CARDS.ODIN: 6,
                    CARDS.TRIBUNAL: 6,
                    CARDS.INFINAUT: 6,
                    CARDS.GIGANTO: 6,
                    CARDS.HULK: 6,
                    CARDS.FIN: 7,
                    CARDS.ZOLA: 6,
                    CARDS.WH: 7
                }[card]

            def can_play(card, loc):
                return cost(card) <= state.energy and state.play_card(card, loc)
            
            def has_engine(card):
                return card.effect in [CARDS.JUBILEE, CARDS.DRAGON_LORD]

            def copied_engine(card):
                return card.effect != card.name and has_engine(card)

            # 1. Jubilee / Dragon Lord
            for c in [CARDS.JUBILEE, CARDS.DRAGON_LORD]:
                if c in state.hand:
                    for loc in empty_locs():
                        if can_play(c, loc):
                            state.energy -= cost(c)
                            state.last_played = c
                            return True

            # 2. Abs Man after Jubilee / Dragon Lord
            if state.last_played in [CARDS.JUBILEE, CARDS.DRAGON_LORD]:
                if CARDS.ABS_MAN in state.hand:
                    for loc in empty_locs():
                        if can_play(CARDS.ABS_MAN, loc):
                            state.energy -= cost(CARDS.ABS_MAN)
                            state.last_played = CARDS.ABS_MAN
                            return True

            # 3. Zola on engine (early split)
            if CARDS.ZOLA in state.hand:
                for loc, cards in state.locations.items():
                    if any(has_engine(c) or copied_engine(c) for c in cards):
                        other_locs = [l for l in state.locations if l != loc]
                        if all(len(state.locations[l]) <= 2 for l in other_locs):
                            if can_play(CARDS.ZOLA, loc):
                                state.energy -= cost(CARDS.ZOLA)
                                state.last_played = CARDS.ZOLA
                                return True

            # 4. Grandmaster
            if CARDS.GRANDMASTER in state.hand:
                candidates = []
                for loc, cards in state.locations.items():
                    if loc == "middle":
                        continue
                    if any(has_engine(c) for c in cards):
                        candidates.append((loc, len(cards)))
                candidates.sort(key=lambda x: x[1])
                for loc, _ in candidates:
                    if can_play(CARDS.GRANDMASTER, loc):
                        state.energy -= cost(CARDS.GRANDMASTER)
                        state.last_played = CARDS.GRANDMASTER
                        return True

            # 5. Iron Lad (if still included)
            if CARDS.IRON_LAD in state.hand:
                for loc in empty_locs():
                    if can_play(CARDS.IRON_LAD, loc):
                        state.energy -= cost(CARDS.IRON_LAD)
                        state.last_played = CARDS.IRON_LAD
                        return True

            # 6. Odin
            if CARDS.ODIN in state.hand:
                for loc, cards in state.locations.items():
                    if len(cards) == 2 and any(has_engine(c) or copied_engine(c) for c in cards):
                        if can_play(CARDS.ODIN, loc):
                            state.energy -= cost(CARDS.ODIN)
                            state.last_played = CARDS.ODIN
                            return True

            # 7. Zola as finisher (largest unit)
            if CARDS.ZOLA in state.hand:
                best = None
                for loc, cards in state.locations.items():
                    if any(c.effect == CARDS.GRANDMASTER or c.effect == CARDS.JUBILEE for c in cards):
                        continue
                    if len(cards) == 0:
                        continue
                    biggest = max(cards, key=lambda c: c.power)
                    if biggest.power >= 9:
                        other_locs = [l for l in state.locations if l != loc]
                        if all(len(state.locations[l]) <= 3 for l in other_locs):
                            best = loc
                if best and can_play(CARDS.ZOLA, best):
                    state.energy -= cost(CARDS.ZOLA)
                    state.last_played = CARDS.ZOLA
                    return True

            # 8. Best raw power finisher
            finishers = [
                CARDS.TRIBUNAL, CARDS.INFINAUT, CARDS.GIGANTO,
                CARDS.IRON_MAN, CARDS.HULK, CARDS.FIN, CARDS.SKAAR
            ]

            best = None
            best_gain = -1

            for c in finishers:
                if c not in state.hand or cost(c) > state.energy:
                    continue
                for loc in state.locations:
                    if c == CARDS.GIGANTO and loc != "left":
                        continue
                    if c == CARDS.INFINAUT and state.played_last_turn:
                        continue
                    gain = powers[c]
                    if c == CARDS.FIN:
                        gain += FIN_EXPECTED_BUFF
                    if c == CARDS.IRON_MAN:
                        gain += sum(card.power for card in state.locations[loc])
                    if any(card.effect == CARDS.IRON_MAN for card in state.locations[loc]):
                        gain *= 2
                    if gain > best_gain:
                        best = (c, loc)
                        best_gain = gain

            if best:
                c, loc = best
                if can_play(c, loc):
                    state.energy -= cost(c)
                    state.last_played = c
                    return True

            return False

            

        log("\n=== GAME START ===")

        curr_state.draw(3)

        for turn in range(1, 8):
            log(f"\n--- TURN {turn} ---")
            curr_state.energy = turn
            curr_state.draw(1)

            while try_play_card(curr_state):
                curr_state.played_this_turn = True

            curr_state.played_last_turn = curr_state.played_this_turn
            curr_state.played_this_turn = False

        log("\n=== GAME END ===")

        #Final state
        location_powers = {}

        TRIBUNAL_ACTIVE = any(
            card.effect == CARDS.TRIBUNAL
            for loc in curr_state.locations.values()
            for card in loc
        )

        for loc in ["left", "middle", "right"]:
            power = sum(card.power for card in curr_state.locations[loc])
            if any(card.effect == CARDS.IRON_MAN for card in curr_state.locations[loc]):
                power *= 2
            location_powers[loc] = power

        if TRIBUNAL_ACTIVE:
            total_power = sum(location_powers.values())
            split = math.floor(total_power / 3)
            for loc in location_powers:
                location_powers[loc] = split
        
        #Statistics
        cards_played = []
        card_location_power = {}

        for loc, cards in curr_state.locations.items():
            for card in cards:
                cards_played.append(card.name.name)
                card_location_power[card.name.name] = location_powers[loc]
        
        total_power = sum(location_powers.values())

        sorted_locs = sorted(location_powers.values(), reverse=True)
        second_highest = sorted_locs[1]

        abs_man_copied = None
        iron_lad_copied = None

        for loc_cards in curr_state.locations.values():
            for card in loc_cards:
                if card.name == CARDS.ABS_MAN and card.effect != CARDS.ABS_MAN:
                    abs_man_copied = card.effect.name
                if card.name == CARDS.IRON_LAD and card.effect != CARDS.IRON_LAD:
                    iron_lad_copied = card.effect.name


        row = {
            "run": test,
            "total_power": total_power,
            "left_power": location_powers["left"],
            "middle_power": location_powers["middle"],
            "right_power": location_powers["right"],
            "second_highest_power": second_highest,
        }

        # Played flags
        played_set = set(cards_played)
        for c in CARDS:
            row[f"played_{c.name}"] = int(c.name in played_set)

        # Location power per card
        for c in CARDS:
            row[f"loc_power_{c.name}"] = card_location_power.get(c.name, 0)
        
        row["abs_man_copied"] = abs_man_copied or ""
        row["iron_lad_copied"] = iron_lad_copied or ""

        writer.writerow(row)
