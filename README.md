![Valcoba CPI Logging](docs/images/banner.png)

# Valcoba CPI Logging

English | [Deutsch](README.de.md)

One script that shows what happened in your integration flow: payload, headers, properties and errors, directly in the monitoring of SAP Cloud Integration. Store it once, use it in all integration flows.

- **Switch it on per integration flow**, without a new deployment of the script.
- **It switches itself off:** set a last day, and nobody forgets the debug logging in production.
- **Hide sensitive fields:** IBAN, salary or whatever you list, in XML and JSON.
- **Find messages by business key:** search for the order number in monitoring.
- **See why a call failed:** status and answer of the other system, not only "HTTP operation failed".

## Setup

1. Create a script collection in Cloud Integration, upload [ValcobaLogging.groovy](script/ValcobaLogging.groovy) and deploy it. Requires **Scripts 2.x**.
2. Add the script collection to your integration flow under **References**.
3. Create the property `log.EnableLogging` in a content modifier, preferably as an externalized parameter.
4. Add a script step, select the script from the collection and enter a function, for example `payload_source`.

## Where to put which function

| Step in the flow | Function | Content | Level |
| --- | --- | --- | --- |
| Start | `payload_source` | payload, headers, properties | TRUE |
| Before the mapping | `payload_logger_before_mapping` | payload | DEBUG |
| After the mapping | `payload_logger_after_mapping` | payload | DEBUG |
| Before the call | `payload_sent` | payload | INFO |
| After the call | `payload_response` | payload, headers, properties | INFO |
| Anywhere | `logStep` | payload, name from the property `log.step` | INFO |
| Exception subprocess | `logExceptionMessage` | error and payload | ERROR |
| Exception subprocess, without payload | `logException` | error only | ERROR |
| Once per flow | `logKeys` | business keys for the search | always |

[All functions and settings](docs/reference.md)

## Levels

| log.EnableLogging | Written |
| --- | --- |
| not set, FALSE | nothing |
| ERROR | errors |
| INFO | plus sent messages and responses |
| DEBUG | plus payloads around the mapping |
| TRUE | everything |

Our recommendation for production: `ERROR`. If you need more for a while, set `log.until` to the last day, for example `2027-01-31`. After that, only errors are written.

## Hide sensitive fields

```
log.maskFields = iban,salary,birthDate
```

The script replaces these fields with `***` in the payload, in headers and properties and in the answer of the other system. Capitalization and namespaces do not matter. If a payload is neither XML nor JSON, or cannot be read, it is left out instead of being written openly.

Without `log.maskFields`, **the payload is written as it is**. Passwords, tokens and cookies in headers and properties are always hidden. Data in unusual places can still stay visible. Check a test message before you switch it on in production.

## Find messages by business key

```
log.keys = OrderNo=/Order/Header/Id; Customer=header.CustomerId; Type=property.docType
```

Add the function `logKeys` once at the beginning. The values appear as custom header properties, and you can search for them in monitoring. This works at every log level.

## Good to know

- Attachments need space on your tenant. SAP limits the storage, so log large payloads only when you need them.
- An error in the logging never stops your interface. It is written to the property `log.error`.
- The script is tested automatically with our [CPI Groovy Tester](https://github.com/valcoba/v-cpi-groovy-tester). You can use it to try out your own scripts as well.
- Error mails without SAP Cloud ALM: see the [Valcoba Integration Kit](https://github.com/valcoba/valcoba-integration-kit).

## Coming from vIntegrationTools-Logging

All function names for your script steps are the same. [What has changed](docs/reference.md#coming-from-vintegrationtools-logging)

## Support

Open an issue or write to sap.services@valcoba.com. You want to know what is going on in your interfaces and need someone to set it up? [Valcoba](https://valcoba.com) does that every day.

## License

[Apache License 2.0](LICENSE), Copyright 2026 Valcoba AG. Provided as is, without warranty. Please test before productive use.
