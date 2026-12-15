# NexSIS for Home Assistant — preview

**Experimental, unofficial, read-only.** Not affiliated with NexSIS, ANSC, AUM Biosync or any SDIS. Never use Home Assistant as an alerting, dispatch, staffing or operational decision system. Keep the official app and official alerting channels active.

This is a standalone Home Assistant integration derived from the *entity contract* of Artemis / Smartemis, not from its private authentication implementation. Inspection of the supplied NexSIS Android package 389.1 confirmed different authentication and availability workflows. A supported third-party API and write permissions have not been established. No official mobile credentials, tokens, private endpoints or APK assets are included.

## What works in this preview

| Mode | Entities and behaviour |
|---|---|
| Android notification | `sensor.nexsis_last_notification` (timestamp), `nexsis_notification` HA event for new NexSIS notifications |
| Authorized HTTPS bridge | `sensor.statut_nexsis` and `sensor.interventions_nexsis` (aggregate count only) |

Neither mode changes personal availability, acknowledges dispatch, or creates intervention history/maps. A notification is not necessarily a dispatch. The bridge is a **proposed integration contract**, not an existing NexSIS API. Use it only with an explicitly authorized data provider. Until such a provider exists, notification mode is the only live mode. No app-session interception, TLS bypass, device registration or automatic availability changes.

## Install this preview

This branch is self-contained and does not change Artemis main. While hosted on a separate branch, install manually:

1. Download the [branch ZIP](https://github.com/purierca/artemis/archive/refs/heads/nexsis-preview.zip).
2. Copy the folder `custom_components/nexsis` to your Home Assistant `/config/custom_components/nexsis`.
3. Restart HA. Go to Settings > Devices & services > Add integration > NexSIS (preview).
4. Select a mode. To use notifications, enable Last notification in the Android Companion app, grant notification access and add NexSIS to its allow list. Choose the corresponding HA sensor in setup.
5. The next new NexSIS notification updates the timestamp and emits a `nexsis_notification` event (listen in Developer tools > Events). The previously posted notification is not replayed at startup.

When moved into a dedicated public repository, the included manifest and hacs.json provide the standard HACS layout. Do not add the Artemis main repository expecting this separate integration.

The Android package is `bio.aum.opsready.nexsis`. No notification body, title, incident identifier, address or credential is copied into this integration's state or events. The source Companion sensor itself may still contain private text: configure the allow list and Recorder exclusions as needed.

Example optional automation (secondary indication only, not a dispatch trigger):
```yaml
alias: NexSIS - secondary indication
triggers:
  - trigger: event
    event_type: nexsis_notification
actions:
  - action: persistent_notification.create
    data:
      title: NexSIS
      message: A new NexSIS notification was received. Open the official app.
mode: queued
```

## Authorized bridge contract (not a NexSIS endpoint)

A trusted, explicitly approved HTTPS data provider may supply a minimal, read-only JSON snapshot via GET using its own bearer token. Do not enter official mobile session credentials. TLS certificate validation is mandatory; redirects are refused. Polling is 60–600 seconds. Missing/stale/malformed data marks sensors unavailable, never falsely reports zero incidents or unavailable personnel.

Example synthetic response:
```json
{
  "observed_at": "2026-12-15T21:00:00Z",
  "status": {
    "label": "DEMONSTRATION",
    "code": "DEMO",
    "next_label": null,
    "next_code": null,
    "next_change": null,
    "available_personnel": null
  },
  "active_intervention_count": 0
}
```
The provider must emit a fresh timezone-aware observation time. No raw incident records, GPS or patient/personnel details are accepted into HA state. The personal availability sensor is read-only and exposes the Artemis-style code and next-change attributes where supplied. Do not infer NexSIS status codes from Smartemis.

## Validation / roadmap

This is an alpha, not production-tested. Before direct access or status writes, obtain the approved interface and authorization model from the relevant SDIS / provider, verify data minimization, actual status semantics and lifecycle, and validate on a non-operational test environment. Keep status writes and incident geolocation disabled until that validation and authorization are in place.

Run `python -m compileall -q custom_components/nexsis` and `python -m unittest discover -s tests -v`.
