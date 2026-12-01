# RuleChain, automation and delivered notifications

One combined child: classroom-node-01, or SIM-classroom-node-01 in laptop simulation.
Filter per-function demoFields/capabilities if physical-only alarms are required.
Status: procedure and tested Gateway interfaces available; **no tenant configured**.
Use installed CoreIOT labels/node capabilities. Do not import a fabricated RuleChain
JSON tied to an unknown version. Save the actual tenant export after successful setup.

## A — Temperature and humidity

1. Duplicate the tenant default RuleChain as `Smart Classroom` (keep Save Timeseries
   path intact), or attach a new chain from its POST_TELEMETRY_REQUEST route. Assign
   it to SmartClassroomNode profile. Enable debug only for the test window.
2. Add Script Filter for numeric temperature >32 (or matching configured threshold):
   `return typeof msg.temperature === 'number' && msg.temperature > 32;`
   Wire True to Create Alarm, type `Classroom High Temperature`, severity MAJOR,
   originator remains the combined classroom child. Include temperature, simulated flag and
   threshold in details. Save timeseries independently on the normal path.
3. False path goes to another filter:
   `return typeof msg.temperature === 'number' && msg.temperature <= 31;`
   True goes to Clear Alarm with exactly the same alarm type. The band 31–32 keeps
   existing state; heartbeat/missing temperature must not clear an alarm.
4. Repeat for humidity >75, clear <=72 if humidity grading/demo is desired.
5. Create Alarm deduplicates the active type/originator; route **Created** to the
   notification action, not every Updated sample. Check installed node relation
   names. This avoids a notification per telemetry sample.
6. Local AUTO uses this same combined child: fan if available, otherwise LED.
   No cross-device relation or separate sensor/control child is required. Optional
   server automation must target this same child and respect capabilities/demoFields;
   do not confuse the local policy with a verified T12 server RuleChain.

## B — Offline and reconnect

1. On incoming child telemetry, filter `msg.online === false`. True -> Create Alarm
   `Classroom Device Offline`, MAJOR. Route Created to notification channel.
2. Separate filter `msg.online === true` -> Clear Alarm with the same type.
   Gateway publishes status transitions and child disconnect; verify both server-side.
3. Add device-profile inactivity alarm or the tenant's device inactivity event path
   for the Gateway and children, with a timeout greater than expected heartbeat.
   This catches a laptop/broker outage, when Python cannot publish online=false.
   Inspect the tenant's supported activity/inactivity rules before enabling them.

## C — Manual remote control

Dashboard control alias must point to the classroom-node-01 child, `setLed` / `setFan`, boolean
params. Two-way widget timeout 15–20 s. Verify command ID in local history, received
ACK, node output and cloud response. Test a missing ACK: result must be timeout with
success=false. Use MANUAL for fixed LED/RGB/fan tests while the node is hot. Fan needs a verified
available driver or explicit demo capability; LED is the hardware fallback.

## T13 delivery — choose one channel the tenant actually supports

Preferred when Notification Center is available:
1. Tenant admin configures an authorized delivery channel (for example the course
   SMTP service). No paid provider is required. If SMTP credentials are unavailable,
   request the course's existing channel rather than inventing one.
2. Add recipient with the actual consenting team email/user. Create a template
   `Smart Classroom Alert` containing device, alarm type, severity, time and the
   simulated flag. Use the template fields offered by the installed editor.
3. Create a notification rule for new relevant alarms and select that template,
   recipient group and channel. Enable it; use Test if supported and record result.
4. Trigger a fresh over-threshold transition or offline event. Open recipient inbox
   and capture the actual delivered message with matching device/alarm/timestamp.

Fallback for versions without Notification Center: Created -> To Email transform
with configured sender/recipient/subject/body -> Send Email external node using the
tenant-approved SMTP configuration. Wire Failure to a debug/log path. Build the body
from the actual alarm details, including simulated provenance. Only deliver on Created.
If neither channel is configured, T13 remains unverified; a local warning or server
alarm alone does not prove notification delivery.

## Validation checklist

- [ ] Record server version, rule name, profile assignment and baseline threshold.
- [ ] Debug trace shows POST_TELEMETRY_REQUEST from the correct child.
- [ ] Heat excursion creates one alarm; sustained excursion does not spam messages.
- [ ] Cooling clears the same alarm; second excursion produces a new transition.
- [ ] Node stop creates offline alarm; restart clears it; laptop stop hits inactivity.
- [ ] Notification provider accepts delivery AND recipient receives the matching message.
- [ ] Manual RPC response correlates node ACK; drop-ACK case returns failure/timeout.
- [ ] Save redacted screenshots, actual exported dashboard/RuleChain and test log.
- [ ] Repeat with real boards; label simulation evidence separately.

Official references: [Create Alarm](https://thingsboard.io/docs/reference/rule-engine/nodes/action/create-alarm/),
[Notification Center](https://thingsboard.io/docs/user-guide/notifications/).
