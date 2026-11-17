class SolarmanCloud:
    @property
    def current_option(self):
        endpoints: list[str] = []
        for i in LOGGER_REGEX["server"].finditer(self.coordinator.device.endpoint.info):
            if (value := i.group(1)) and not value.startswith(",,") and (endpoint := value.split(",")) and endpoint not in endpoints:
                endpoints.append(endpoint)
        if endpoints:
            self._attr_extra_state_attributes["endpoints"] = endpoints
            return "Enabled" if not endpoints[0][2].endswith("443") else "Encrypted"
        if self._attr_extra_state_attributes["endpoints"]:
            return "Disabled"
        return None
