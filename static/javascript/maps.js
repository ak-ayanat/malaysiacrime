/* Shared Leaflet helpers. Keep stored icon identifiers compatible with old reports. */
var CrimeMaps = {
    create: function (id, lat, lng, zoom, options) {
        var map = L.map(id, options || {scrollWheelZoom: false})
            .setView([lat, lng], zoom);
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }).addTo(map);
        return map;
    },
    number: function (value, fallback) {
        var number = parseFloat(value);
        return isFinite(number) ? number : fallback;
    },
    sync: function (map, includeBounds) {
        function set(name, value) {
            var field = document.getElementById('id_' + name);
            if (field) field.value = value;
        }
        function update() {
            var center = map.getCenter();
            set('lat', center.lat);
            set('lng', center.lng);
            set('zoom', map.getZoom());
            if (includeBounds) {
                var bounds = map.getBounds();
                set('top', bounds.getNorth());
                set('right', bounds.getEast());
                set('bottom', bounds.getSouth());
                set('left', bounds.getWest());
            }
        }
        map.on('moveend zoomend', update);
        update();
    },
    picker: function (map, iconName) {
        var field = document.getElementById('id_icon');
        var marker = L.marker(map.getCenter(), {icon: crimeIcon(iconName), interactive: false}).addTo(map);
        field.value = crimeIconName(iconName);
        map.on('move', function () { marker.setLatLng(map.getCenter()); });
        var names = {default: 'G_DEFAULT_ICON', rempit: 'REMPIT_ICON', gun: 'GUN_ICON',
                     skull: 'SKULL_ICON', parang: 'PARANG_ICON', rape: 'RAPE_ICON'};
        Object.keys(names).forEach(function (key) {
            var button = document.getElementById('id_icon_' + key);
            if (!button) return;
            function select() {
                field.value = names[key];
                marker.setIcon(crimeIcon(names[key]));
            }
            button.setAttribute('role', 'button');
            button.setAttribute('tabindex', '0');
            button.setAttribute('aria-label', 'Select ' + key + ' marker');
            button.onclick = select;
            button.onkeydown = function (event) {
                if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    select();
                }
            };
        });
        CrimeMaps.sync(map, false);
    }
};
