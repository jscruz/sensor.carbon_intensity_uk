# Carbon Intensity UK sensor

[![GitHub Release][releases-shield]][releases]

[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]](LICENSE)

[![hacs][hacsbadge]][hacs]
![Project Maintenance][maintenance-shield]
[![BuyMeCoffee][buymecoffeebadge]][buymecoffee]

[![Discord][discord-shield]][discord]
[![Community Forum][forum-shield]][forum]

_Component to integrate with [Carbon Intensity UK][carbon_intensity_uk]._

**This component will set up the following platforms.**

Platform | Description
-- | --
`sensor` | Show info from Carbon Intensity UK API.

The sensor retrieves information using [Carbon Intensity UK API library](https://github.com/jscruz/carbonintensity)

![alt Sensor attributes][attributesimg]

## Installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jscruz&repository=sensor.carbon_intensity_uk&category=integration)

1. Using the tool of choice open the directory (folder) for your HA configuration (where you find `configuration.yaml`).
2. If you do not have a `custom_components` directory (folder) there, you need to create it.
3. In the `custom_components` directory (folder) create a new folder called `carbon_intensity_uk`.
4. Download _all_ the files from the `custom_components/carbon_intensity_uk/` directory (folder) in this repository.
5. Place the files you downloaded in the new directory (folder) you created.
6. Restart Home Assistant
7. In the HA UI go to "Configuration" -> "Integrations" click "+" and search for "Carbon Intensity UK"

Using your HA configuration directory (folder) as a starting point you should now also have this:

```text
custom_components/carbon_intensity_uk/.translations/en.json
custom_components/carbon_intensity_uk/.translations/nb.json
custom_components/carbon_intensity_uk/.translations/sensor.nb.json
custom_components/carbon_intensity_uk/__init__.py
custom_components/carbon_intensity_uk/binary_sensor.py
custom_components/carbon_intensity_uk/config_flow.py
custom_components/carbon_intensity_uk/const.py
custom_components/carbon_intensity_uk/manifest.json
custom_components/carbon_intensity_uk/sensor.py
custom_components/carbon_intensity_uk/switch.py
```

## Configuration is done in the UI

<!---->

If the Carbon Intensity API is down when you add the integration, a well-formed postcode is still accepted. Home Assistant shows "Retrying setup" and creates the sensors once the API responds again.

## Forecast graph

To plot up to 48 hours of regional carbon intensity, install the optional
[ApexCharts Card](https://github.com/RomRider/apexcharts-card#installation).
Add a **Manual** card to your dashboard and paste the YAML below. Replace
`entity` with the ID of your **Current Intensity** sensor if it differs.

```yaml
type: custom:apexcharts-card
header:
  show: true
  title: Carbon Intensity Forecast
  show_states: false
now:
  show: true
graph_span: 48h
span:
  start: hour
series:
  - entity: sensor.carbon_intensity_uk_current_intensity
    name: Forecast
    extend_to: false
    data_generator: |
      return (entity.attributes.forecast ?? []).map(({ from, intensity }) => [
        Date.parse(from),
        intensity,
      ]);
```

The graph starts at the current hour. Each point shows the hourly average in
gCO2/kWh at the start of its period. If the API supplies a shorter forecast,
the line stops at the last available point.

## Contributions are welcome!

If you want to contribute to this please read the [Contribution guidelines](CONTRIBUTING.md)

## Credits

The forecast and low-carbon data in this integration build on work from the community:

- [@jfparis](https://github.com/jfparis): the hourly forecast and the optimal low-carbon windows
- [@alanmcgore](https://github.com/alanmcgore): the regional low-carbon generation percentage

Thank you both!

***

[carbon_intensity_uk]: https://github.com/jscruz/sensor.carbon_intensity_uk
[buymecoffee]: https://www.buymeacoffee.com/jscruz
[buymecoffeebadge]: https://img.shields.io/badge/buy%20me%20a%20coffee-donate-yellow.svg?style=for-the-badge
[commits-shield]: https://img.shields.io/github/commit-activity/y/jscruz/sensor.carbon_intensity_uk?style=for-the-badge
[commits]: https://github.com/jscruz/sensor.carbon_intensity_uk/commits/master
[hacs]: https://github.com/custom-components/hacs
[hacsbadge]: https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge
[discord]: https://discord.gg/Qa5fW2R
[discord-shield]: https://img.shields.io/discord/330944238910963714.svg?style=for-the-badge
[attributesimg]: attributes.png
[forum-shield]: https://img.shields.io/badge/community-forum-brightgreen.svg?style=for-the-badge
[forum]: https://community.home-assistant.io/
[license-shield]: https://img.shields.io/github/license/jscruz/sensor.carbon_intensity_uk.svg?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/maintainer-Jorge%20Cruz%20%40jscruz-blue.svg?style=for-the-badge
[releases-shield]: https://img.shields.io/github/release/jscruz/sensor.carbon_intensity_uk.svg?style=for-the-badge
[releases]: https://github.com/jscruz/sensor.carbon_intensity_uk/releases
