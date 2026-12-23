"""How each source table maps to the common tables. Every value is a SQL expression over `r`, one source row.

A field left as NULL is not published by that registry; it is listed in core.datasets.not_published.
"""

from dataclasses import dataclass

# Registry wording (upper case) -> common status. A value missing here stops the load.
STATUS = {
    **dict.fromkeys(["ACTIVE", "GOOD STANDING", "GOOD_STAND", "ISSUED", "REINSTATED", "LISTED", "GROUPED", "PARTIALLY SURRENDERED",
                     "RENEWAL PENDING", "RENEWAL APPLICATION", "TRANSFER APPLICATION", "ACTIVE PENDING", "ACTIVE PENDING PROCEEDINGS",
                     "ACTIVE PENDING TRANSFER", "REQUESTED FOR LEASE", "APPL_LEASE", "APPL_EXTEN", "APPL_EXEMP"], "active"),
    **dict.fromkeys(["PENDING", "NEW APPLICATION", "APPLICATION", "RECORDED"], "pending"),
    **dict.fromkeys(["HOLD", "ON_HOLD", "SUSPENDED", "HOLD SPECIAL CIRCUMSTANCES APPLY", "HOLD PENDING EXTENSION OF TIME",
                     "LATE RENEWAL APPLICATION", "APPL_RFF"], "on_hold"),
    **dict.fromkeys(["CONVERTED", "LEASED"], "converted"),
    **dict.fromkeys(["CANCELLED", "CANCELED", "EXPIRED", "WITHDRAWN", "REFUSED", "REJECTED", "RELINQUISHED", "INACTIVE", "EXPIRED (TO BE REMOVED AT 10:00 AM)"], "ended"),
}


@dataclass(frozen=True)
class Tenure:
    id: str
    type: str
    type_original: str = "NULL"
    mineral: str = "'mineral'"
    status_original: str = "NULL"
    name: str = "NULL"
    issue: str = "NULL"
    due: str = "NULL"
    end: str = "NULL"
    area: str = "NULL"
    work_dollars: str = "NULL"
    work_required: str = "NULL"
    work_filings: str = "NULL"
    work_note: str = "NULL"
    holders: str = "NULL"
    holder_format: str = "whole"
    holder_percent: str = "NULL"
    holder_number: str = "NULL"
    join: str = ""


@dataclass(frozen=True)
class Ground:
    id: str
    status: str
    reason: str
    reason_original: str = "NULL"
    minerals: str = "'all'"
    reopens: str = "NULL"
    where: str = "true"


YT = dict(id="r.grant_number", type_original="r.drafting_tenure_type", status_original="r.tenure_status", issue="r.recorded_date::date",
          due="r.expiry_date::date", holders="r.owner_name", holder_format="dash_pct")
NX = dict(holders="r.owners", holder_format="paren_pct", end="r.cancel_dt::date")  # NWT and Nunavut share a layout
# Nunavut has an issue date in the year 2121. Blank anything impossible; the original stays in `attributes`.
SANE = "CASE WHEN {0} < now() + interval '3 years' THEN {0}::date END"
COAL = dict(id="concat_ws('/', r.lic_num, r.nts, r.quarter)", type="'exploration_licence'", type_original="'Coal exploration licence'", mineral="'coal'",
            status_original="r.status", issue="core.text_date(r.eff_date)", holders="r.owner")
BY_NAME = "CASE WHEN {0} ILIKE '%lease%' THEN 'lease' WHEN {0} ILIKE '%claim%' THEN 'claim' WHEN {0} ILIKE '%licen%' THEN 'exploration_licence' WHEN {0} ILIKE '%permit%' THEN 'permit' ELSE 'other' END"

TENURES = {
    "on_claims": Tenure("r.tenure_number_id", "'claim'", "r.title_type_desc", status_original="r.tenure_status_desc", issue="r.issue_date::date",
                        due="r.claim_due_date::date", holders="r.holder", holder_format="pct_name"),
    "on_leases": Tenure("r.tenure_number_id", "'lease'", "r.title_type_desc", area="r.area_in_hectares"),
    "on_licences_of_occupation": Tenure("r.tenure_number_id", "'licence_of_occupation'", "r.title_type_desc", area="r.area_in_hectares"),
    "on_patents": Tenure("r.tenure_number_id", "'patent'", "r.title_type_desc", area="r.area_in_hectares"),
    "bc_tenures": Tenure("r.tenure_number_id::text", "CASE WHEN r.title_type_description ILIKE '%cell title submission%' THEN 'claim' ELSE " + BY_NAME.format("r.title_type_description") + " END", "r.title_type_description",
                         "CASE r.tenure_type_code WHEN 'M' THEN 'mineral' WHEN 'P' THEN 'placer' WHEN 'C' THEN 'coal' ELSE 'unknown' END",
                         "CASE WHEN r.tenure_sub_type_description = 'APPLICATION' THEN 'Application' ELSE 'Listed' END", "r.claim_name",
                         "nullif(r.issue_date, '1900-01-01')", "nullif(r.good_to_date, '1900-01-01')", "r.termination_date", "r.area_in_hectares",
                         work_filings="r.statement_of_work_event_count", work_note="'Number of work statements registered, not dollars'",
                         holders="r.owner_name", holder_percent="r.percent_ownership", holder_number="r.client_number_id::text"),
    "qc_active_titles": Tenure("r.tit_no", "CASE WHEN r.ter_code IN ('CDC','CL','CLD') THEN 'claim' WHEN r.ter_code IN ('BM','BEX') THEN 'lease' ELSE 'other' END",
                               "r.ter_code", "CASE WHEN r.ter_code = 'BEX' THEN 'quarry' WHEN r.ter_code = 'AMO' THEN 'unknown' ELSE 'mineral' END",
                               "r.sti_des_an", issue="r.tit_dat_em", due="r.tit_dat_ex", area="r.tit_suprf", work_dollars="r.tit_cre_cu", work_required="r.tit_tr_req",
                               work_note="'work_dollars is unused excess credit, not total spending'", holders="r.det_list", holder_format="qc_list"),
    "sk_dispositions": Tenure("r.disposit_1", "CASE WHEN r.disposit_1 ~ '^(MC|S-|CBS)' THEN 'claim' WHEN r.disposit_1 ~ '^ML' THEN 'lease' WHEN r.disposit_1 ~ '^(MPP|PMP|MP)' THEN 'permit' ELSE 'other' END",
                              "substring(r.disposit_1 from '^[A-Z]+')", status_original="r.disposit_3", issue="r.effectived::date", due="r.goodstandi::date",
                              holders="r.owners", holder_format="colon_pct"),
    "yt_quartz_claims": Tenure(**YT, type="'claim'", name="r.claim_name"),
    "yt_quartz_leases": Tenure(**YT, type="'lease'", name="r.claim_name"),
    "yt_placer_claims": Tenure(**YT, type="'claim'", name="r.claim_name", mineral="'placer'"),
    "yt_placer_leases": Tenure(**YT, type="'lease'", mineral="'placer'"),
    "nu_claims": Tenure("r.claim_num", "'claim'", "'Mineral claim'", status_original="r.claim_stat", name="r.claim_name", issue=SANE.format("r.issue_date"), due="r.anniv_dt::date", area="r.area_ha", **NX),
    "nu_leases": Tenure("r.lease_num", "'lease'", "'Mining lease'", status_original="r.lease_stat", issue="r.issue_dt::date", due="r.term_expiry_date::date", area="r.area_ha", **NX),
    "nu_permits": Tenure("r.permit_num", "'permit'", "'Prospecting permit'", status_original="r.permit_sta", issue="r.issue_dt::date", area="r.current_ha", **NX),
    "nu_coal": Tenure(**COAL, area="r.area_ha"),
    "nt_claims": Tenure("r.claim_num", "'claim'", "'Mineral claim'", status_original="r.claim_stat", name="r.claim_name", issue="r.issue_dt", due="r.anniv_dt", area="r.area_ha", **NX),
    "nt_leases": Tenure("r.lease_num", "'lease'", "'Mining lease'", status_original="r.lease_stat", issue="r.issue_dt", due="r.term_expir", area="r.area_ha", **NX),
    "nt_permits": Tenure("r.permit_num", "'permit'", "'Prospecting permit'", status_original="r.permit_sta", issue="r.issue_dt", area="r.current_ha", **NX),
    "nt_coal": Tenure(**COAL, area="r.hectare"),
    "ns_mineral_rights": Tenure("r.tenure_num", BY_NAME.format("r.ttl_typ_ds"), "r.ttl_typ_ds", "CASE WHEN r.ttl_typ_ds ILIKE '%coal%' THEN 'coal' ELSE 'mineral' END",
                                "r.status_ds", issue="r.issue_date", due="r.expry_dat", end="r.trmntn_dt", area="r.area_hec", holders="r.holdr_name"),
    "mb_claims": Tenure("r.cnumber", "'claim'", "'Mining claim'", status_original="q.mineral_tenure_status_code", name="r.cname", issue="core.text_date(r.recorded)",
                        due="core.text_date(r.expires)", area="r.hectares", holders="r.holder",
                        join="LEFT JOIN src.mb_claims_imaqs q ON q.tenure_number_id = r.cnumber"),
    "mb_leases": Tenure("concat_ws('-', r.lease_type, r.lease_num)", "'lease'", "r.lease_type", "CASE WHEN r.lease_type = 'SL' THEN 'surface' ELSE 'mineral' END",
                        name="r.lease_name", holders="r.holder"),
    "mb_exploration_licences": Tenure("r.mel_number", "'exploration_licence'", "'Mineral exploration licence'", status_original="r.status", issue="core.text_date(r.recording)",
                                      due="core.text_date(r.anniv_dat)", holders="r.holder"),
    "nl_staked_claims": Tenure("r.license_nbr", "'exploration_licence'", "'Map staked licence'", status_original="r.status", issue="core.text_date(r.issdate)",
                               due="core.text_date(r.expirydate)", work_dollars="nullif(regexp_replace(r.total_exp, '[^0-9.]', '', 'g'), '')::numeric",
                               work_note="'Total expenditure reported on the licence'", holders="r.client_name"),
    "nb_claims": Tenure("r.tenure_number_id", "CASE r.tenure_type_code WHEN 'M' THEN 'claim' ELSE 'other' END", "r.tenure_type_code"),
}

OPEN_REASON = "'The registry lists this parcel as open'"
NT_LAND = dict(id="r.objectid::text", status="CASE WHEN r.classification ILIKE '%subsurface%' THEN 'restricted' ELSE 'unknown' END",
               reason="CASE WHEN r.classification ILIKE '%subsurface%' THEN 'Withdrawn land, subsurface' ELSE 'Withdrawn land, surface only' END",
               reason_original="concat_ws(' | ', r.classification, r.legislation)", where="r.repealdate IS NULL OR r.repealdate > now()")

GROUND = {
    "on_grid": Ground("r.cell_key_id",
                      "CASE WHEN r.cell_status_code = 'A' AND r.cell_reason_code = 'N' THEN 'open' WHEN r.cell_status_code = 'U' AND r.cell_reason_code <> 'P'"
                      " THEN CASE WHEN h.held THEN 'held' ELSE 'restricted' END ELSE 'unknown' END",
                      "CASE WHEN r.cell_status_code = 'A' AND r.cell_reason_code = 'N' THEN " + OPEN_REASON +
                      " WHEN r.cell_status_code = 'A' THEN 'Listed as available with a code the registry has not explained'"
                      " WHEN r.cell_reason_code = 'P' THEN 'Pending' WHEN h.held THEN 'Unavailable; a tenure covers the cell centre' ELSE 'Unavailable; no tenure covers the cell centre' END",
                      "concat(r.cell_status_code, ',', r.cell_reason_code)", reopens="r.cell_reopening_date"),
    "on_alienations": Ground("r.feature_ref_id::text", "CASE WHEN r.alienation_class IN ('Wm','Wsm') THEN 'restricted' ELSE 'unknown' END",
                             "CASE WHEN r.alienation_class IN ('Wm','Wsm') THEN 'Mining rights withdrawn' WHEN r.alienation_class = 'Ws' THEN 'Surface rights withdrawn' ELSE 'Notice or condition' END",
                             "concat_ws(' | ', r.alienation_class, r.alien_description)"),
    "bc_reserves": Ground("r.site_number_id::text",
                          "CASE WHEN r.mta_site_order_restr_desc IN ('No Registration Reserve','Heritage/Historic Site') THEN 'restricted' ELSE 'unknown' END",
                          "r.mta_site_order_restr_desc", "concat_ws(' | ', r.mta_site_order_restr_desc, trim(r.mta_site_reason_description))", "lower(r.reserve_type)"),
    "qc_available_land": Ground("r.pol_no_seq::text", "CASE WHEN z.reason IS NOT NULL THEN 'restricted' WHEN r.terr_prive = 'O' THEN 'unknown' ELSE 'open' END",
                                "CASE WHEN z.reason IS NOT NULL THEN 'Listed as open, but its centre is in: ' || z.reason WHEN r.terr_prive = 'O' THEN 'Listed as open, but on private land' ELSE " + OPEN_REASON + " END", "r.loca"),
    "qc_pending": Ground("r.pol_no_seq::text", "'unknown'", "'Application pending'",
                         "count(*) OVER (PARTITION BY r.pol_no_seq) || ' application(s) on this parcel | ' || r.loca"),
    "qc_restrictions": Ground("r.con_no_seq::text", "CASE WHEN r.con_code IN ('6','8','9') THEN 'restricted' ELSE 'unknown' END", "r.con_des_an",
                              "concat_ws(' | ', r.con_code, r.typ_des_an)"),
    "sk_reopening": Ground("r.shortdesc", "'unknown'", "'Closed; reopening date posted'", "r.itemstatus",
                           reopens="to_timestamp(r.reopenedon, 'MM/DD/YYYY HH:MI:SS AM')::timestamp AT TIME ZONE 'America/Regina'"),
    "sk_lapsed": Ground("r.disposit_1", "'unknown'", "'Lapsed; closed until a reopening notice'"),
    "yt_withdrawn": Ground("r.area_withdrawn_id::text", "'restricted'", "'Withdrawn from staking'", "r.withdrawn_type",
                           "concat_ws(' and ', CASE WHEN r.withdrawn_quartz_ind = 'Y' THEN 'mineral' END, CASE WHEN r.withdrawn_placer_ind = 'Y' THEN 'placer' END, CASE WHEN r.withdrawn_coal_ind = 'Y' THEN 'coal' END)"),
    "nt_withdrawals": Ground(**NT_LAND),
    "nt_protected": Ground(**NT_LAND),
    "nt_interim_withdrawals": Ground(**NT_LAND),
    "mb_restricted": Ground("r.site_number_id::text", "CASE WHEN r.with_type ILIKE 'all mineral%' AND r.status IN ('Final','RSM Signed') THEN 'restricted' ELSE 'unknown' END",
                            "CASE WHEN r.status IN ('Final','RSM Signed') THEN 'Mining restricted' ELSE 'Restriction not final' END",
                            "concat_ws(' | ', r.with_type, r.status, r.type)"),
    "mb_potash_withdrawals": Ground("r.potash_withdrawls_py_id::text", "CASE WHEN trim(r.status) = 'FINAL' THEN 'restricted' ELSE 'unknown' END",
                                    "'Potash withdrawal'", "trim(r.status)", "'potash'"),
    "nl_cancelled_rights": Ground("coalesce(r.license_nbr, 'object-' || r.objectid)", "'unknown'", "'Cancelled; not yet reopened'", "r.status::text"),
    "nl_mineral_tenure": Ground("r.objectid::text", "CASE WHEN r.typedesc = 'Mining Lease' THEN 'held' ELSE 'restricted' END", "coalesce(r.typedesc, 'Not stated')", "r.typedesc"),
}

# Kept as published only: past records, or a companion table another mapping joins to.
SOURCE_ONLY = {"on_claim_history", "nl_historical_claims", "mb_claims_imaqs"}
