![Valcoba CPI Logging](docs/images/banner.png)

# Valcoba CPI Logging

[English](README.md) | Deutsch

Ein Script, das zeigt, was in eurem Integration Flow passiert ist: Payload, Header, Properties und Fehler, direkt im Monitoring der SAP Cloud Integration. Einmal ablegen, in allen Integration Flows verwenden.

- **Pro Integration Flow einschaltbar**, ohne das Script neu zu deployen.
- **Schaltet sich selbst ab:** Ihr setzt einen letzten Tag, und niemand vergisst das Debug-Logging in der Produktion.
- **Blendet heikle Felder aus:** IBAN, Lohn oder was immer ihr auflistet, in XML und JSON.
- **Findet Nachrichten über die Belegnummer:** Sucht im Monitoring direkt nach der Bestellung.
- **Zeigt, warum ein Aufruf scheitert:** Status und Antwort des anderen Systems, nicht nur «HTTP operation failed».

## Einrichten

1. Legt in der Cloud Integration eine Script Collection an, ladet [ValcobaLogging.groovy](script/ValcobaLogging.groovy) hoch und deployt sie. Voraussetzung ist **Scripts 2.x**.
2. Fügt die Script Collection in eurem Integration Flow unter **References** hinzu.
3. Legt in einem Content Modifier die Property `log.EnableLogging` an, am besten als externalisierten Parameter.
4. Fügt einen Script-Schritt ein, wählt das Script aus der Collection und tragt eine Funktion ein, zum Beispiel `payload_source`.

## Welche Funktion wohin

| Stelle im Flow | Funktion | Inhalt | Stufe |
| --- | --- | --- | --- |
| Anfang | `payload_source` | Payload, Header, Properties | TRUE |
| Vor dem Mapping | `payload_logger_before_mapping` | Payload | DEBUG |
| Nach dem Mapping | `payload_logger_after_mapping` | Payload | DEBUG |
| Vor dem Aufruf | `payload_sent` | Payload | INFO |
| Nach dem Aufruf | `payload_response` | Payload, Header, Properties | INFO |
| Überall | `logStep` | Payload, Name aus der Property `log.step` | INFO |
| Exception Subprocess | `logExceptionMessage` | Fehler und Payload | ERROR |
| Exception Subprocess, ohne Payload | `logException` | nur der Fehler | ERROR |
| Einmal pro Flow | `logKeys` | Belegnummern für die Suche | immer |

[Alle Funktionen und Einstellungen (Englisch)](docs/reference.md)

## Stufen

| log.EnableLogging | Geschrieben wird |
| --- | --- |
| nicht gesetzt, FALSE | nichts |
| ERROR | Fehler |
| INFO | zusätzlich gesendete Nachrichten und Antworten |
| DEBUG | zusätzlich die Payloads rund ums Mapping |
| TRUE | alles |

Unsere Empfehlung für die Produktion: `ERROR`. Braucht ihr eine Zeit lang mehr, setzt `log.until` auf den letzten Tag, zum Beispiel `2027-01-31`. Danach werden nur noch Fehler geschrieben.

## Heikle Felder ausblenden

```
log.maskFields = iban,salary,birthDate
```

Das Script ersetzt diese Felder durch `***`: in der Payload, in Headern und Properties und in der Antwort des anderen Systems. Gross- und Kleinschreibung sowie Namespaces spielen keine Rolle. Ist eine Payload weder XML noch JSON oder nicht lesbar, wird sie weggelassen statt offen geschrieben.

Ohne `log.maskFields` wird **die Payload so geschrieben, wie sie ist**. Passwörter, Tokens und Cookies in Headern und Properties sind immer ausgeblendet. An ungewöhnlichen Stellen können Daten trotzdem sichtbar bleiben. Prüft deshalb eine Testnachricht, bevor ihr das Logging in der Produktion einschaltet.

## Nachrichten über die Belegnummer finden

```
log.keys = OrderNo=/Order/Header/Id; Customer=header.CustomerId; Type=property.docType
```

Fügt am Anfang einmal die Funktion `logKeys` ein. Die Werte erscheinen als Custom Header Properties, und ihr könnt im Monitoring danach suchen. Das funktioniert auf jeder Stufe.

## Gut zu wissen

- Anhänge brauchen Platz auf eurem Tenant. SAP begrenzt den Speicher, schreibt grosse Payloads also nur bei Bedarf mit.
- Ein Fehler im Logging hält eure Schnittstelle nie auf. Er steht in der Property `log.error`.
- Das Script wird automatisch mit unserem [CPI Groovy Tester](https://github.com/valcoba/v-cpi-groovy-tester) getestet. Damit könnt ihr auch eure eigenen Scripts ausprobieren.
- Fehlermails ohne SAP Cloud ALM: siehe [Valcoba Integration Kit](https://github.com/valcoba/valcoba-integration-kit).

## Umstieg von vIntegrationTools-Logging

Alle Funktionsnamen für eure Script-Schritte sind gleich geblieben. [Was sich geändert hat (Englisch)](docs/reference.md#coming-from-vintegrationtools-logging)

## Support

Eröffnet ein Issue oder schreibt an sap.services@valcoba.com. Ihr möchtet wissen, was in euren Schnittstellen passiert, und braucht jemanden, der es einrichtet? Das macht [Valcoba](https://valcoba.com) jeden Tag.

## Lizenz

[Apache License 2.0](LICENSE), Copyright 2026 Valcoba AG. Ohne Gewährleistung. Bitte vor dem produktiven Einsatz testen.
