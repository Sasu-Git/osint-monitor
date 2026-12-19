"""Collector -> tier map and the set of tiers that have enabled collectors.

Kept free of heavy imports so status commands and the post-deploy check can use it without loading models.
"""

COLLECTOR_TIERS: dict[str, str] = {
    # Hot: lightweight real-time checks, pre-narrative signals
    "ADSBTrackCollector": "hot",
    "DNSHealthMonitor": "hot",
    "CurrencyCollector": "hot",
    "CommodityMonitor": "hot",
    "DefenseStockMonitor": "hot",
    "SeismicExplosionDetector": "hot",
    # Warm: match actual source update frequency
    "RSSCollector": "warm",
    "NitterCollector": "warm",
    "TravelAdvisoryCollector": "warm",
    "OONICollector": "warm",
    "FlightRouteMonitor": "warm",
    "GDELTCollector": "warm",
    "SubmarineCableMonitor": "warm",
    "BGPMonitor": "warm",              # ~160 s of RIPE queries: longer than the hot interval
    # Cold: everything else (slow-updating, rate-limited, heavy)
    "NASAFIRMSCollector": "cold",
    "USGSSeismicCollector": "cold",
    "ACLEDCollector": "cold",
    "SanctionsCollector": "cold",
    "NVDCollector": "cold",
    "UNHCRCollector": "cold",
    "IAEACollector": "cold",
    "WikipediaEditMonitor": "cold",
    "SECDefenseMonitor": "cold",
    "DocumentCollector": "cold",
    "FinanceBridgeCollector": "cold",
    "CongressCollector": "cold",
    "NOTAMCollector": "cold",
    "ADSBCollector": "hot",
    "COMTRADECollector": "cold",
    "SAMContractMonitor": "cold",
    "USAspendingDoDCollector": "cold",   # contracts.enabled in sources.yaml
    "SatelliteTracker": "cold",
    "RIPEAtlasMonitor": "hot",
    # Browser-based collectors
    "XForYouCollector": "warm",
}


TIERS = ("hot", "warm", "cold")


def active_tiers(disabled: set[str] | None = None) -> set[str]:
    """Tiers with at least one collector class not listed in tiers.disabled_collectors.

    Collectors absent from the map run in the cold tier, so cold always stays active."""
    if disabled is None:
        from osint_monitor.core.config import load_sources_config
        disabled = set(load_sources_config().tiers.disabled_collectors)
    active = {tier for cls, tier in COLLECTOR_TIERS.items() if cls not in disabled}
    active.add("cold")
    return active
