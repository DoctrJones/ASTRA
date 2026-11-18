import json, random, math
from .config import project_path

with open(project_path("Star_Data.json"), "r") as f:
    Star_Data = json.load(f)
with open(project_path("Model_Data.json"), "r") as f:
    Model = json.load(f)["system"]

def PoissonSample(key, lamb):
    random.seed(key)
    if lamb <= 0:
        return 0
    L = math.exp(-lamb)
    k = 0
    p = 1.0
    while True:
        k += 1
        p *= random.random()
        if p <= L:
            return k - 1

def Sigmoid(z):
    return 1.0 / (1.0 + math.exp(-z))

def TruncatedRayleigh(sigma, cap):
    """One Rayleigh(sigma) draw truncated to [0, cap], by inverting the CDF over
    [0, F(cap)] (a single random() call, so seed streams stay predictable)."""
    if sigma <= 0 or cap <= 0:
        return 0.0
    u = random.uniform(0.0, 1.0 - math.exp(-cap**2 / (2 * sigma**2)))
    return min(cap, sigma * math.sqrt(-2.0 * math.log(1.0 - u)))

def FluxEquivalentDistance(sma_AU, eccentricity):
    """Circular-orbit distance that receives the same orbit-averaged starlight
    as an orbit with this SMA and eccentricity: a * (1 - e^2)^(1/4).
    (Average flux over an eccentric orbit is L / (4 pi a^2 sqrt(1 - e^2)).)"""
    return sma_AU * (1.0 - eccentricity**2) ** 0.25

def BodyOrbitShape(key, body_type_tag, slot, params):
    """Orbit shape for one body: eccentricity, inclination to the system plane,
    longitude of ascending node and argument of periapsis (degrees).
    slot = the body's position within its type (0 = innermost), so the draw does
    not depend on how many bodies of other types exist. params: Model_Data system.orbits.<type>."""
    random.seed(key + body_type_tag + "orbit" + str(slot))
    return {
        "eccentricity":        TruncatedRayleigh(params["eccentricity_sigma"], params["eccentricity_max"]),
        "inclination":         TruncatedRayleigh(params["inclination_sigma_deg"], params["inclination_max_deg"]),
        "ascending_node":      random.uniform(0.0, 360.0),
        "argument_periapsis":  random.uniform(0.0, 360.0),
    }

def BodyCountLambda(Star_Class, Star_Metallicity):
    BaseRate = Star_Data[Star_Class][0]['lambda']
    params = Model["body_count"]
    clamp = params["metallicity_clamp"]
    FeH_Multiplier = 1.0 + params["metallicity_multiplier"] * max(min(Star_Metallicity, clamp), -clamp)
    return BaseRate * FeH_Multiplier

def BodyGiantProbability(Star_Metallicity, Star_Mo):
    params = Model["giant_probability"]
    k = params["k"]
    x0 = params["x0"]
    z = k * (Star_Metallicity - x0)
    p = Sigmoid(z)
    if Star_Mo is not None:
        p *= (1.0 + params["star_mass_boost"] * (max(Star_Mo - 1.0, 0.0)))
    return max(0.0, min(params["max"], p))

def BodyZoneDistribution(key, Star_Class, Star_Metallicity, Star_Mo, N):
    Star_Info = Star_Data[Star_Class][0]
    random.seed(key + "zones")
    weights = Star_Info["zone_weights"]
    boost = Model["zone_distribution"]["metallicity_boost"]
    rocky = weights["rocky"] * (1 + boost * Star_Metallicity)
    giant = weights["giant"] * (1 + boost * Star_Metallicity)
    Body_GiantProbability = BodyGiantProbability(Star_Metallicity, Star_Mo)
    giant *= Body_GiantProbability
    total = rocky + giant
    rocky /= total
    giant /= total
    zones = random.choices(["rocky", "giant"], weights=[rocky, giant], k=N)
    zones.sort(key=lambda z: 0 if z == "rocky" else 1)
    Body_RockyCount = zones.count("rocky")
    Body_GiantCount = zones.count("giant")
    return zones, Body_RockyCount, Body_GiantCount

def GenerateBeltPopulation(key, belt_tag, Star_Metallicity, Star_Mo, belt_zone, has_giant, suffix="belt"):
    """Generates dwarf body count and SMAs for a belt region.
    belt_tag: 'inner' or 'outer'
    belt_zone: [min_AU, max_AU]
    has_giant: bool — whether the system has any giant bodies
    Returns (count, [sma_list])"""
    random.seed(key + suffix + belt_tag)
    params = Model["belts"]
    # Base lambda by belt type
    base_lambda = params["inner_lambda"] if belt_tag == "inner" else params["outer_lambda"]
    # Metallicity boost: more metals = more debris
    feh_factor = 1.0 + params["metallicity_boost"] * max(min(Star_Metallicity, 1.0), -1.0)
    # Giant shepherding: giants increase belt population (captured/corralled debris)
    giant_factor = params["giant_shepherding"] if has_giant else 1.0
    lamb = base_lambda * feh_factor * giant_factor
    lamb = max(params["lambda_range"][0], min(lamb, params["lambda_range"][1]))
    # Poisson sample for count
    if lamb <= 0:
        return 0, []
    L = math.exp(-lamb)
    k = 0
    p = 1.0
    while True:
        k += 1
        p *= random.random()
        if p <= L:
            count = max(0, k - 1)
            break
    if count == 0:
        return 0, []
    # Generate SMAs within belt bounds with minimum spacing (Model_Data system.belts)
    spacing = params["min_spacing_au"]
    belt_min, belt_max = belt_zone
    if belt_max - belt_min < spacing * count:
        count = max(1, int((belt_max - belt_min) / spacing))
    smas = []
    current_min = belt_min
    for _ in range(count):
        sma = round(random.uniform(current_min, belt_max), 3)
        smas.append(sma)
        current_min = sma + spacing
        if current_min >= belt_max:
            break
    smas.sort()
    return len(smas), smas

def MutualHillRadius(sma_AU, m1_Me, m2_Me, star_Mo):
    """Calculates the mutual Hill radius for two bodies at a given SMA.
    Used to derive physically grounded minimum orbital separations."""
    Earth_Mass_kg = 5.972e24
    Sol_Mass_kg   = 1.989e30
    m1_kg  = m1_Me * Earth_Mass_kg
    m2_kg  = m2_Me * Earth_Mass_kg
    M_star = star_Mo * Sol_Mass_kg
    return sma_AU * ((m1_kg + m2_kg) / (3 * M_star)) ** (1.0 / 3.0)

def GladmanMinSeparation(sma_AU, m1_Me, m2_Me, star_Mo, k):
    """Minimum stable orbital separation using the Gladman (1993) criterion:
    delta > k * R_mH  where R_mH is the mutual Hill radius.
    k per body type is in Model_Data system.placement (giants use a larger k
    to account for the representative mass underestimating actual giant masses).
    Returns minimum separation in AU."""
    return k * MutualHillRadius(sma_AU, m1_Me, m2_Me, star_Mo)

def BodySMAPlacement(key, N, zone_min, zone_max, star_Mo, rep_mass_Me, body_type_tag, k):
    """Places N bodies within [zone_min, zone_max] using Hill-radius-derived
    minimum separations (Gladman 1993).

    Uses a representative mass (rep_mass_Me) to estimate spacing before
    individual body masses are known.

    The minimum separation is proportional to SMA, so neighbouring orbits need
    a fixed minimum ratio (1 + gap), and the number of bodies that fit follows
    exactly from zone_max / zone_min. Bodies are then placed inside-out, each
    drawn uniformly between the previous body's minimum neighbour distance and
    an upper limit that still leaves room for the bodies after it at minimum
    spacing. Every body that fits is placed, and no pair is closer than the
    Gladman limit.

    If N bodies cannot fit in the zone even at minimum spacing, count is
    reduced to the maximum that physically fits. Returns the final SMA list.

    rep_mass_Me and k per body type: Model_Data system.placement.
    """
    if N <= 0 or zone_max <= zone_min:
        return []

    random.seed(key + body_type_tag)

    # Minimum ratio between neighbouring orbits: 1 + k * (mutual Hill radius / SMA)
    ratio = 1.0 + GladmanMinSeparation(1.0, rep_mass_Me, rep_mass_Me, star_Mo, k=k)

    # How many bodies fit at minimum spacing; always place at least 1
    max_fit  = 1 + int(math.log(zone_max / zone_min) / math.log(ratio))
    N_actual = max(1, min(N, max_fit))

    smas        = []
    current_min = zone_min
    for i in range(N_actual):
        # Highest SMA that still leaves room for the remaining bodies at minimum spacing
        upper = zone_max / ratio ** (N_actual - 1 - i)
        sma   = random.uniform(current_min, upper)
        smas.append(sma)
        current_min = sma * ratio

    # Round to 4 significant figures for small orbits (at least 3 decimals), so
    # rounding can't eat the tiny gaps around low-mass stars.
    return [round(a, max(3, 3 - math.floor(math.log10(a)))) for a in smas]

def FitEccentricitiesToGaps(smas, eccentricities, star_Mo, rep_mass_Me, k):
    """Reduces eccentricities that are too large for the gaps BodySMAPlacement left.

    Neighbours must keep the Gladman distance (k mutual Hill radii) between the
    inner body's apoapsis a(1+e) and the outer body's periapsis a(1-e). Where a
    pair's drawn eccentricities break that, both are scaled down by the same
    factor until it just holds. Positions never move, so tightly packed systems
    end up near-circular, as real compact multi-planet systems are.
    smas and eccentricities are innermost first. Returns the fitted list."""
    ratio = 1.0 + GladmanMinSeparation(1.0, rep_mass_Me, rep_mass_Me, star_Mo, k=k)
    ecc = list(eccentricities)
    # One inner-to-outer pass is enough: shrinking a body's eccentricity only
    # ever makes its other pair easier to satisfy
    for j in range(len(smas) - 1):
        allowed = smas[j + 1] / smas[j] / ratio   # largest (1+e_in)/(1-e_out) the gap allows
        if (1 + ecc[j]) / (1 - ecc[j + 1]) > allowed:
            denom = ecc[j] + allowed * ecc[j + 1]
            scale = max(0.0, (allowed - 1) / denom) if denom > 0 else 0.0
            ecc[j] *= scale
            ecc[j + 1] *= scale
    return ecc

def RandomNumberSet(key, N, min, max, S):
    """Legacy fixed-spacing SMA placement. Retained for belt population
    (belt bodies are tiny and fixed spacing is appropriate there).
    Main body placement now uses BodySMAPlacement() instead."""
    if N <= 0:
        return []
    random.seed(key)
    numbers_list = []
    random_numbers = [random.uniform(min, max) for n in range(N)]
    random_numbers = [round(n, 3) for n in random_numbers]
    random_numbers = sorted(random_numbers, key=float)
    smallest_value = random_numbers[0] + S
    numbers_list.append(smallest_value)
    for i in range(N - 1):
        random_numbers = [random.uniform(smallest_value, max) for n in range(N)]
        random_numbers = [round(n, 3) for n in random_numbers]
        random_numbers = sorted(random_numbers, key=float)
        smallest_value = round(random_numbers[0] + S, 3)
        numbers_list.append(smallest_value)
    return numbers_list
