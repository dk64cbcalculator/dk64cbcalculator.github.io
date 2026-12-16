"""A script to convert DK64 settings strings into the cb_calc format"""

# Python built-ins
import collections
import json
import sys

# Randomizer stuff
try:
    from randomizer.ProtoSerializer import settings_string_to_form_data
except ImportError:  # We are being imported in the v5 repo
    from randomizer.SettingStrings import decrypt_settings_string_enum as settings_string_to_form_data
from randomizer.Settings import Settings
from randomizer.ItemPool import TrainingBarrelAbilities
from randomizer.Lists.Switches import SwitchData
from randomizer.Enums.Switches import Switches
from randomizer.Enums.SwitchTypes import SwitchType
from randomizer.Enums.Kongs import Kongs
from randomizer.Enums.Items import Items
from randomizer.Enums.Settings import ActivateAllBananaports, ClimbingStatus, TrainingBarrels
try:
    from randomizer.Enums.Settings import CannonStatus
except ImportError:  # We are being imported in the v5 repo
    class CannonStatus:
        normal = 0
    Settings.cannon_status = CannonStatus.normal
from randomizer.Enums.Types import Types

BARRIERS = {
    "japes_coconut_gates": ["selectJapesFreeKong"],
    "japes_shellhive_gate": ["selectJapesShellhive"],
    "aztec_tunnel_door": ["switchAztecTunnel"],
    "aztec_5dtemple_switches": ["switchAztec5DT"],
    "aztec_llama_switches": ["switchAztecLlama"],
    "aztec_tiny_temple_ice": ["switchAztecIce"],
    "factory_production_room": ["switchFactoryProd"],
    "factory_testing_gate": ["switchFactoryTesting"],
    "galleon_lighthouse_gate": ["selectGalleonLighthouse"],
    "galleon_shipyard_area_gate": ["selectGalleonPeanut"],
    "galleon_seasick_ship": ["switchGalleonSeasick"],
    "galleon_treasure_room": ["switchGalleonTreasure"],
    "castle_crypt_doors": ["switchCryptDoors"],
    # Both gates are controlled by the same settings toggle
    "forest_green_tunnel": ["selectForestGreenTunnelFeather", "selectForestGreenTunnelPineapple"],
    "forest_yellow_tunnel": ["selectForestYellowTunnel"],
    "caves_igloo_pads": ["switchCavesIgloo"],
    "caves_ice_walls": ["selectCavesGoneCave", "selectCavesSnideCave", "selectCavesBoulderCave"],

    # Unused, but included so we can import accurately
    "helm_punch_gates": None,
    "helm_star_gates": None,
}


def handle_switchsanity(settings):
    if not settings.switchsanity_enabled:
        return None

    assignments = {
        Switches.JapesFeather: settings.switchsanity_switch_japes_to_hive,
        Switches.JapesRambi: settings.switchsanity_switch_japes_to_rambi,
        Switches.JapesPainting: settings.switchsanity_switch_japes_to_painting_room,
        Switches.JapesDiddyCave: settings.switchsanity_switch_japes_to_cavern,
        Switches.JapesFreeKong: settings.switchsanity_switch_japes_free_kong,
        Switches.AztecBlueprintDoor: settings.switchsanity_switch_aztec_to_kasplat_room,
        Switches.AztecLlamaCoconut: settings.switchsanity_switch_aztec_llama_front,
        Switches.AztecLlamaGrape: settings.switchsanity_switch_aztec_llama_side,
        Switches.AztecLlamaFeather: settings.switchsanity_switch_aztec_llama_back,
        Switches.GalleonLighthouse: settings.switchsanity_switch_galleon_to_lighthouse_side,
        Switches.GalleonShipwreck: settings.switchsanity_switch_galleon_to_shipwreck_side,
        Switches.GalleonCannonGame: settings.switchsanity_switch_galleon_to_cannon_game,
        Switches.FungiYellow: settings.switchsanity_switch_fungi_yellow_tunnel,
        Switches.FungiGreenFeather: settings.switchsanity_switch_fungi_green_tunnel_near,
        Switches.FungiGreenPineapple: settings.switchsanity_switch_fungi_green_tunnel_far,

        Switches.AztecGuitar: settings.switchsanity_switch_aztec_to_connector_tunnel,

        Switches.AztecQuicksandSwitch: settings.switchsanity_switch_aztec_sand_tunnel,

        # Isles has no CBs.
        Switches.IslesMonkeyport: None,
        Switches.IslesHelmLobbyGone: None,
        Switches.IslesAztecLobbyFeather: None,
        Switches.IslesFungiLobbyFeather: None,
        Switches.IslesSpawnRocketbarrel: None,

        # Unlike Japes, the other kong unlocks don't impact the world, so they don't matter for CBs.
        Switches.AztecOKONGPuzzle: None,
        Switches.AztecLlamaPuzzle: None,
        Switches.FactoryFreeKong: None,
    }
    if hasattr(Switches, "FactoryDarkRoomGrate"):  # Charge-or-punch switches, new to v6
        assignments |= {
            Switches.FactoryDarkRoomGrate: settings.switchsanity_switch_factory_dark_grate,
            Switches.FactoryToyMonsterGrate: settings.switchsanity_switch_factory_monster_grate,
            Switches.CavesGoneCave: settings.switchsanity_switch_caves_gone_cave,
            Switches.CavesSnideCave: settings.switchsanity_switch_caves_snide_cave,
            Switches.CavesBoulderCave: settings.switchsanity_switch_caves_boulder_cave,

            # These are in Isles, so they gate no CBs
            Switches.CavesLobbyBP: None,
            Switches.CavesLobbyLava: None,
            Switches.AztecLobbyGong: None,

            # These two switches are switchsanitied but don't lock any CBs, so I'm omitting them for brevity.
            Switches.FactoryArcadeTunnelGrate: None,
            Switches.AztecGongTower: None,
        }
    # Some legacy names (to be removed at some point)
    name_overrides = {
        Switches.JapesFeather: "JapesShellhive",
        Switches.GalleonShipwreck: "GalleonPeanut",
        Switches.FungiYellow: "ForestYellowTunnel",
        Switches.FungiGreenFeather: "ForestGreenTunnelFeather",
        Switches.FungiGreenPineapple: "ForestGreenTunnelPineapple",
    }
    guns = {
        Kongs.donkey: "Coconut",
        Kongs.diddy: "Peanut",
        Kongs.lanky: "Grape",
        Kongs.tiny: "Feather",
        Kongs.chunky: "Pineapple",
    }
    instruments = {
        Kongs.donkey: "Bongos",
        Kongs.diddy: "Guitar",
        Kongs.lanky: "Trombone",
        Kongs.tiny: "Sax",
        Kongs.chunky: "Triangle",
    }
    smashes = {
        Kongs.diddy: "Charge",
        Kongs.chunky: "Punch",
    }

    overrides = {}
    for switch in SwitchData:
        assigned = assignments[switch]
        if assigned is None:
            continue
        switch_name = name_overrides.get(switch, switch.name)
        if SwitchData[switch].switch_type == SwitchType.GunSwitch:
            if assigned.name == "random":
                # Random-per-seed switchsanity just uses a placeholder, since it can never collapse with another requirement.
                overrides[switch_name] = f"{switch_name}Random"
            elif assigned.name == "any":
                overrides[switch_name] = "AnyGun"
            elif guns[Kongs(assigned.value)] != guns[SwitchData[switch].kong]:
                overrides[switch_name] = guns[Kongs(assigned.value)]
        elif SwitchData[switch].switch_type == SwitchType.InstrumentPad:
            if assigned.name == "random":
                # Random-per-seed switchsanity just uses a placeholder, since it can never collapse with another requirement.
                overrides[switch_name] = f"{switch_name}Random"
            elif assigned.name == "any":
                overrides[switch_name] = "AnyInstrument"
            elif instruments[Kongs(assigned.value)] != instruments[SwitchData[switch].kong]:
                overrides[switch_name] = instruments[Kongs(assigned.value)]
        elif SwitchData[switch].switch_type == SwitchType.SlamSwitch:
            pass # The calculator doesn't support this yet
        elif SwitchData[switch].switch_type in (SwitchType.PunchGrate, SwitchType.IceWall):
            if assigned.name == "random":
                overrides[switch_name] = f"{switch_name}Random"
            elif smashes[Kongs(assigned.value)] != smashes[SwitchData[switch].kong]:
                overrides[switch_name] = smashes[Kongs(assigned.value)]
    return overrides


def settings_to_config(str):
    settings = Settings(settings_string_to_form_data(str))

    config = collections.defaultdict(list)
    config["galleon_water"] = {"lowered": "Low", "raised": "High"}[settings.galleon_water.name]
    config["fungi_time"] = {"day": "Day", "night": "Night", "dusk": "Dusk", "progressive": "Progressive"}[settings.fungi_time.name]
    if hasattr(Types, "FungiTime") and Types.FungiTime in settings.shuffled_location_types:
        config["fungi_time"] = "Shuffled"

    for barrier in settings.remove_barriers_selected:
        if BARRIERS[barrier.name]:
            config["barriers"] += BARRIERS[barrier.name]
    if settings.activate_all_bananaports == ActivateAllBananaports.all:
        config["barriers"].append("switchAllWarps")
    moves_lists = zip(settings.starting_moves_lists, settings.starting_moves_list_counts)
    # Unshuffled training barrels give all four moves, even if the starting move lists don't include them.
    if settings.training_barrels == TrainingBarrels.normal:
        moves_lists = [(TrainingBarrelAbilities(), 4)]

    # The calculator diverges from the enum name only for Swim.
    for moves, count in moves_lists:
        if len(moves) > count:
            continue
        for move in moves:
            if move == Items.Swim:
                config["starting_moves"].append("Diving")
            elif move in TrainingBarrelAbilities():
                config["starting_moves"].append(move.name)

    # Climbing, Cannons, and Slam come from their own settings, but the calculator treats every move you start with the same way.
    if settings.climbing_status == ClimbingStatus.normal:
        config["starting_moves"].append("Climbing")
    if settings.cannon_status == CannonStatus.normal:
        config["starting_moves"].append("Cannons")
    if settings.start_with_slam:
        config["starting_moves"].append("Slam")

    config["full_medal"] = int(settings.medal_cb_req)
    if Types.HalfMedal in settings.shuffled_location_types:
        # "Half" medals do not have to be strictly 50% of the full medal (mirrors Spoiler.py).
        config["half_medal"] = max(1, int(config["full_medal"] * (int(settings.half_medal_percentage) / 100)))

    if switchsanity := handle_switchsanity(settings):
        config["switchsanity"] = switchsanity
    return dict(config)


if __name__ == '__main__':
    print(json.dumps(settings_to_config(sys.argv[1])))