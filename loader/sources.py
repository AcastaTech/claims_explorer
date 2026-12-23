"""Every dataset we load. `name` is also its table name in the src schema."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Dataset:
    name: str
    jur: str
    url: str
    kind: str = "arcgis"  # arcgis | wfs | zip
    layer: str | None = None  # layer inside a zip
    date_column: str | None = None  # column holding the source's own extract date


# code: (name, cleared to publish, licence, note)
JURISDICTIONS = {
    "ON": ("Ontario", False, "King's Printer for Ontario; commercial use needs written permission", "Private until permission arrives"),
    "BC": ("British Columbia", True, "Open Government Licence - British Columbia", "Pending claim applications are not published"),
    "QC": ("Quebec", True, "GESTIM digital data user agreement", "Derived products only; do not redistribute raw files"),
    "YT": ("Yukon", True, "Open Government Licence - Yukon", "Physical staking: recent claims may be missing"),
    "NU": ("Nunavut", True, "Open Government Licence - Canada", None),
    "SK": ("Saskatchewan", True, "Government of Saskatchewan Standard Unrestricted Use Data Licence 2.0", None),
    "NS": ("Nova Scotia", True, "Open Government Licence - Nova Scotia", "STALE: check source_date on the ingestion run"),
    "NT": ("Northwest Territories", False, "Open Government Licence - Northwest Territories (text not yet read)", "Physical staking"),
    "MB": ("Manitoba", False, "OpenMB licence likely; not confirmed for this service", "Physical staking in unsurveyed areas"),
    "NL": ("Newfoundland and Labrador", False, "GeoAtlas disclaimer: no digital copy to third parties", "Private until permission arrives"),
    "NB": ("New Brunswick", False, "Open Government Licence on the portal; service metadata says not to distribute", "No holder, status or dates published"),
    "AB": ("Alberta", True, "Open Government Licence - Alberta", "NOT LOADED: the download server returns 404"),
    "PE": ("Prince Edward Island", False, "none", "NOT LOADED: paper registry only"),
}

ON = "https://ws.lioservices.lrc.gov.on.ca/arcgis2/rest/services/MLAS/mlas_op/MapServer"
BC = "https://openmaps.gov.bc.ca/geo/pub/WHSE_MINERAL_TENURE."
QC = "https://diffusion.mern.gouv.qc.ca/Public/GESTIM/telechargements/Province_shape/"
SK = "https://gis.saskatchewan.ca/arcgis/rest/services/Economy/Mineral_Tenure_Crown_Dispositions/MapServer"
NU = "https://geo.sac-isc.gc.ca/geomatics/rest/services/Donnees_Ouvertes-Open_Data"
YT = "https://mapservices.gov.yk.ca/arcgis/rest/services/GeoYukon/GY_Mining/MapServer"
NT = "https://www.geomatics.gov.nt.ca/Downloads/Vector/Mineral_Tenure/MineralTenureAll.zip"
NT_LAND = "https://www.apps.geomatics.gov.nt.ca/arcgis/rest/services/GNWT/PlanningCadastre_LCC/MapServer"
MB = "https://rdmaps.gov.mb.ca/arcgis/rest/services/MapGallery/Mineral_Dispositions/MapServer"
MB_IMAQS = "https://rdmaps.gov.mb.ca/arcgis/rest/services/iMaQs/imaqsMining/MapServer"
NL = "https://dnrmaps.gov.nl.ca/arcgis/rest/services/GeoAtlas/Mineral_Lands/MapServer"
NB = "https://gis-erd-der.gnb.ca/server/rest/services/OpenData/Mineral_Claims/MapServer"

DATASETS = [
    Dataset("on_claims", "ON", f"{ON}/1"),
    Dataset("on_leases", "ON", f"{ON}/3"),
    Dataset("on_licences_of_occupation", "ON", f"{ON}/4"),
    Dataset("on_patents", "ON", f"{ON}/5"),
    Dataset("on_claim_history", "ON", f"{ON}/9"),
    Dataset("on_alienations", "ON", f"{ON}/11"),
    Dataset("on_grid", "ON", f"{ON}/0"),
    Dataset("bc_tenures", "BC", BC + "MTA_ACQUIRED_TENURE_SVW", "wfs"),
    Dataset("bc_reserves", "BC", BC + "MTA_SITE_SP", "wfs"),
    Dataset("qc_active_titles", "QC", QC + "TITRES_ACTIFS_ACTIVE_TITLES.zip", "zip"),
    Dataset("qc_pending", "QC", QC + "TITRES%20DEMANDE_TITLES%20PENDING_ALL.zip", "zip"),
    Dataset("qc_restrictions", "QC", QC + "AUTRES.zip", "zip", "CONTRAINTES_RESTRICTIONS"),
    Dataset("qc_available_land", "QC", QC + "TERRAIN%20OUVERT_AVAILABLE%20LAND_ALL.zip", "zip"),
    Dataset("sk_dispositions", "SK", f"{SK}/0"),
    Dataset("sk_reopening", "SK", f"{SK}/2"),
    Dataset("sk_lapsed", "SK", f"{SK}/3"),
    Dataset("yt_quartz_claims", "YT", f"{YT}/36"),
    Dataset("yt_quartz_leases", "YT", f"{YT}/37"),
    Dataset("yt_placer_claims", "YT", f"{YT}/11"),
    Dataset("yt_placer_leases", "YT", f"{YT}/12"),
    Dataset("yt_withdrawn", "YT", f"{YT}/54"),
    Dataset("nu_claims", "NU", f"{NU}/Claim_minier_NU_Mineral_Claim/MapServer/0"),
    Dataset("nu_leases", "NU", f"{NU}/Bail_minier_NU_Mining_Lease/MapServer/0"),
    Dataset("nu_permits", "NU", f"{NU}/Permis_exploration_NU_Prospecting_Permit/MapServer/0"),
    Dataset("nu_coal", "NU", f"{NU}/Licence_exploration_houille_NU_Coal_Exploration_Licence/MapServer/0"),
    Dataset("ns_mineral_rights", "NS", "https://novascotia.ca/natr/meb/data/exe/dp493v1gd.ZIP", "zip", "t493nsal_mineral_rights_dp", "extrct_dt"),
    Dataset("nt_claims", "NT", NT, "zip", "MineralClaims"),
    Dataset("nt_leases", "NT", NT, "zip", "MiningLeases"),
    Dataset("nt_permits", "NT", NT, "zip", "ProspectingPermits"),
    Dataset("nt_coal", "NT", NT, "zip", "CoalExplorationLicences"),
    Dataset("nt_withdrawals", "NT", f"{NT_LAND}/15"),
    Dataset("nt_protected", "NT", f"{NT_LAND}/17"),
    Dataset("nt_interim_withdrawals", "NT", f"{NT_LAND}/20"),
    Dataset("mb_claims", "MB", f"{MB}/1"),
    Dataset("mb_claims_imaqs", "MB", f"{MB_IMAQS}/3"),
    Dataset("mb_leases", "MB", f"{MB}/2"),
    Dataset("mb_exploration_licences", "MB", f"{MB}/3"),
    Dataset("mb_restricted", "MB", f"{MB}/21"),
    Dataset("mb_potash_withdrawals", "MB", f"{MB}/22"),
    Dataset("nl_staked_claims", "NL", f"{NL}/0"),
    Dataset("nl_historical_claims", "NL", f"{NL}/2"),
    Dataset("nl_cancelled_rights", "NL", f"{NL}/3"),
    Dataset("nl_mineral_tenure", "NL", f"{NL}/5"),
    Dataset("nb_claims", "NB", f"{NB}/0"),
]
