from .stellar import (
    StellarClass, GalaxyPosition, StellarSphereOfInfluence, StellarSpectralType,
    StellarMetallicity, StellarAbsoluteMagnitude, StellarGoldilocksBoundary,
    StellarIceLine, StellarRockyZone, StellarInnerBelt, StellarGiantZone, StellarOuterBelt
)
from .orbital import (
    PoissonSample, Sigmoid, BodyCountLambda, BodyGiantProbability,
    BodyZoneDistribution, RandomNumberSet, GenerateBeltPopulation,
    MutualHillRadius, GladmanMinSeparation, BodySMAPlacement,
    TruncatedRayleigh, FluxEquivalentDistance, BodyOrbitShape, FitEccentricitiesToGaps
)
from .planetary import (
    BodyMassGeneration, BodyRadiusGeneration, BodyVolumeCalculation,
    BodyDensityCalculation, BodySurfaceGravity, BodyCoreCalculation,
    BodyOrbitalMechanicsCalculation, BodyAxialTilt
)
from .atmosphere import (
    BodyEscapeVelocity, BodyThermalVelocity, BodyGasRetention, BodyGeochemistry, BodyGasComposition,
    BodyAtmosphereMassFraction, BodyMeanMolecularWeight, BodySurfacePressureCalculation,
    BodyBareTemperature, BodyAlbedo, BodyGreenhouseFactor, BodyCorrectedTemperature,
    BodyAtmospherics, GAS_TABLE
)
from .tectonics import (
    TectonicActivity, TectonicPlateCount, TectonicMaxElevation, TectonicMaxDepth,
    TectonicOceanCoverage, TectonicVolcanicActivity, TectonicErosionRate,
    TectonicGeneratePlates, TectonicBoundaryType, TectonicGenerateBoundaries,
    TectonicGenerateHeightmap, BodyTectonics
)
from .moons import (
    MoonRocheLimit, MoonStableZone, MoonMassGeneration,
    MoonDensityGeneration, MoonRadiusFromDensity,
    MoonSurfaceGravity, MoonDynamoFactor, MoonTidalAtmosphereGate,
    MoonOrbitalEccentricity, MoonOrbitalPeriod, MoonOrbitalSpeed,
    MoonTidalHeating, MoonTidalVolcanicFactor,
    MoonType, MoonTectonicsStub, GenerateMoon, GenerateMoons
)
from .habitability import (
    HabitabilityRangeScore, HabitabilityCheckOverrides, HabitabilityAtmosphereScore,
    HabitabilityBiochemistryScore, HabitabilityDetermineTier, BodyHabitability,
    HabitabilityTidalEnergyScore, HabitabilityEnergyScore,
    GAS_NAME_MAP
)

# AstraFunctions groups everything imported above under one name, so callers can
# write AstraFunctions.StellarClass(...). It is built from the imports, so a new
# function only needs adding to the import list.
import types as _types

AstraFunctions = type("AstraFunctions", (), {
    _name: staticmethod(_obj) if isinstance(_obj, _types.FunctionType) else _obj
    for _name, _obj in list(globals().items())
    if not _name.startswith("_") and not isinstance(_obj, _types.ModuleType)
})
