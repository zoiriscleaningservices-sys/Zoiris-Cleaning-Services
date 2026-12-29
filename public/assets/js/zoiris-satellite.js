/*! Zoiris Cleaning Services LLC - Lazy-Loaded 3D Aerial Satellite Territory Explorer */
(function () {
  "use strict";

  var ML_VERSION = "4.7.1";
  var ML_JS = "https://unpkg.com/maplibre-gl@" + ML_VERSION + "/dist/maplibre-gl.js";
  var ML_CSS = "https://unpkg.com/maplibre-gl@" + ML_VERSION + "/dist/maplibre-gl.css";
  var HQ = [-88.0399, 30.6954];

  var OVERVIEW = { center: [-87.93, 30.58], zoom: 9.55, mobZoom: 8.75, pitch: 52, mobPitch: 42, bearing: -14 };

  var REGION_VIEWS = {
    mobile: { center: [-88.12, 30.69], zoom: 10.6, bearing: -12 },
    eastern: { center: [-87.84, 30.55], zoom: 10.6, bearing: 14 },
    beaches: { center: [-87.84, 30.27], zoom: 9.9, bearing: 4 },
    neighborhoods: { center: [-87.97, 30.62], zoom: 9.9, bearing: -8 }
  };

  var LOCATIONS = [
    { name: "Mobile", href: "/mobile-al/", lat: 30.6954, lng: -88.0399, zoom: 12.6, bearing: -10, badge: "Primary Metro Hub", core: true },
    { name: "Spring Hill", href: "/spring-hill-mobile-al/", lat: 30.6985, lng: -88.1389, zoom: 13.4, bearing: -6, badge: "Mobile · 36608", core: true },
    { name: "Cottage Hill", href: "/cottage-hill-mobile-al/", lat: 30.6502, lng: -88.1461, zoom: 13.4, bearing: -8, badge: "West Mobile · 36609", core: true },
    { name: "West Mobile", href: "/west-mobile-al/", lat: 30.6881, lng: -88.1862, zoom: 12.6, bearing: 6, badge: "Mobile · 36695", core: true },
    { name: "Saraland", href: "/saraland-al/", lat: 30.8207, lng: -88.0706, zoom: 12.8, bearing: -6, badge: "North Mobile", core: true },
    { name: "Semmes", href: "/semmes-al/", lat: 30.7796, lng: -88.2603, zoom: 12.6, bearing: 10, badge: "West Mobile County", core: true },
    { name: "Theodore", href: "/theodore-al/", lat: 30.5477, lng: -88.1753, zoom: 12.6, bearing: -14, badge: "South Mobile County", core: true },
    { name: "Tillmans Corner", href: "/tillmans-corner-al/", lat: 30.5815, lng: -88.2128, zoom: 12.8, bearing: -10, badge: "Mobile County · 36619", core: false },
    { name: "Grand Bay", href: "/grand-bay-al/", lat: 30.4721, lng: -88.3444, zoom: 12.4, bearing: -8, badge: "Southwest Mobile", core: false },
    { name: "Daphne", href: "/daphne-al/", lat: 30.6279, lng: -87.8721, zoom: 13.0, bearing: 18, badge: "Eastern Shore", core: true },
    { name: "Lake Forest", href: "/lake-forest-daphne-al/", lat: 30.6258, lng: -87.8878, zoom: 13.5, bearing: 16, badge: "Daphne · 36526", core: false },
    { name: "Spanish Fort", href: "/spanish-fort-al/", lat: 30.7230, lng: -87.8659, zoom: 12.8, bearing: 12, badge: "Eastern Shore", core: true },
    { name: "Fairhope", href: "/fairhope-al/", lat: 30.5209, lng: -87.8791, zoom: 13.2, bearing: 22, badge: "Eastern Shore", core: true },
    { name: "Point Clear", href: "/point-clear-al/", lat: 30.4861, lng: -87.9111, zoom: 13.5, bearing: 24, badge: "Bayfront Estates", core: false },
    { name: "Foley", href: "/foley-al/", lat: 30.3971, lng: -87.6685, zoom: 12.6, bearing: 10, badge: "South Baldwin", core: true },
    { name: "Robertsdale", href: "/robertsdale-al/", lat: 30.5571, lng: -87.7047, zoom: 12.8, bearing: 8, badge: "Central Baldwin", core: false },
    { name: "Bay Minette", href: "/bay-minette-al/", lat: 30.8944, lng: -87.7913, zoom: 12.4, bearing: 6, badge: "North Baldwin", core: false },
    { name: "Dauphin Island", href: "/dauphin-island-al/", lat: 30.2509, lng: -88.1713, zoom: 12.8, bearing: -18, badge: "Barrier Island", core: true },
    { name: "Gulf Shores", href: "/gulf-shores-al/", lat: 30.2772, lng: -87.7024, zoom: 12.8, bearing: 14, badge: "Pleasure Island", core: true },
    { name: "Orange Beach", href: "/orange-beach-al/", lat: 30.2940, lng: -87.5954, zoom: 12.8, bearing: 18, badge: "Pleasure Island", core: true },
    { name: "Ono Island", href: "/ono-island-al/", lat: 30.2856, lng: -87.5082, zoom: 13.5, bearing: 16, badge: "Orange Beach · 36561", core: false }
  ];

  var mlPromise = null;
  function loadMapLibre() {
    if (window.maplibregl) return Promise.resolve(window.maplibregl);
    if (mlPromise) return mlPromise;
    mlPromise = new Promise(function (resolve, reject) {
      if (!document.querySelector('link[href*="maplibre-gl.css"]')) {
        var lk = document.createElement("link");
        lk.rel = "stylesheet";
        lk.href = ML_CSS;
        document.head.appendChild(lk);
      }
      var sc = document.createElement("script");
      sc.src = ML_JS;
      sc.async = true;
      sc.onload = function () {
        if (window.maplibregl) resolve(window.maplibregl);
        else reject(new Error("MapLibre unavailable"));
      };
      sc.onerror = function () { reject(new Error("MapLibre load failed")); };
      document.head.appendChild(sc);
    });
    return mlPromise;
  }

  function hasWebGL() {
    try {
      var c = document.createElement("canvas");
      return !!(window.WebGLRenderingContext && (c.getContext("webgl2") || c.getContext("webgl") || c.getContext("experimental-webgl")));
    } catch (_) {
      return false;
    }
  }

  function mountGoogleFallback(host, lat, lng, zoom) {
    var f = document.createElement("iframe");
    f.title = "Interactive Aerial Satellite Map of Service Territory";
    f.src = "https://maps.google.com/maps?q=" + encodeURIComponent(lat + "," + lng) + "&t=k&z=" + (zoom || 11) + "&ie=UTF8&iwloc=&output=embed";
    f.style.width = "100%";
    f.style.height = "100%";
    f.style.border = "0";
    f.loading = "lazy";
    f.referrerPolicy = "no-referrer-when-downgrade";
    host.innerHTML = "";
    host.appendChild(f);
    return f;
  }

  function buildArcsGeoJSON() {
    var features = [];
    for (var i = 0; i < LOCATIONS.length; i++) {
      var t = LOCATIONS[i];
      if (t.name === "Mobile") continue;
      var mx = (HQ[0] + t.lng) / 2 - 0.12 * (t.lat - HQ[1]);
      var my = (HQ[1] + t.lat) / 2 + 0.12 * Math.abs(t.lng - HQ[0]) + 0.012;
      var coords = [];
      for (var s = 0; s <= 24; s++) {
        var u = s / 24;
        var inv = 1 - u;
        coords.push([
          inv * inv * HQ[0] + 2 * inv * u * mx + u * u * t.lng,
          inv * inv * HQ[1] + 2 * inv * u * my + u * u * t.lat
        ]);
      }
      features.push({
        type: "Feature",
        properties: { name: t.name, core: t.core },
        geometry: { type: "LineString", coordinates: coords }
      });
    }
    return { type: "FeatureCollection", features: features };
  }

  function createStyle(isMobile) {
    var layers = [
      { id: "aerial-satellite-base", type: "raster", source: "esri-satellite", paint: { "raster-saturation": -0.06, "raster-contrast": 0.08, "raster-brightness-max": 0.96 } },
      { id: "aerial-boundaries-labels", type: "raster", source: "esri-reference", paint: { "raster-opacity": 0.78 } }
    ];
    var sources = {
      "esri-satellite": {
        type: "raster",
        tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
        tileSize: 256,
        attribution: "Imagery © Esri, Maxar, Earthstar Geographics",
        maxzoom: 18
      },
      "esri-reference": {
        type: "raster",
        tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}"],
        tileSize: 256,
        maxzoom: 18
      }
    };
    if (!isMobile) {
      sources.openfreemap = { type: "vector", url: "https://tiles.openfreemap.org/planet" };
      layers.push({
        id: "zoiris-3d-buildings",
        source: "openfreemap",
        "source-layer": "building",
        type: "fill-extrusion",
        minzoom: 12.8,
        paint: {
          "fill-extrusion-color": "#4B39B8",
          "fill-extrusion-opacity": 0.38,
          "fill-extrusion-height": ["coalesce", ["get", "render_height"], 14],
          "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0]
        }
      });
    }
    return { version: 8, sources: sources, layers: layers };
  }

  function formatCoords(lat, lng) {
    return Math.abs(lat).toFixed(4) + "° N, " + Math.abs(lng).toFixed(4) + "° W";
  }

  function addZoomControls(host, map, onReset) {
    var ctrls = document.createElement("div");
    ctrls.className = "z-map-ctrls";
    ctrls.innerHTML =
      '<button type="button" data-zmap-act="in" aria-label="Zoom in satellite map">+</button>' +
      '<button type="button" data-zmap-act="out" aria-label="Zoom out satellite map">−</button>' +
      (onReset ? '<button type="button" data-zmap-act="reset" aria-label="Reset satellite map overview">Overview</button>' : "");
    ctrls.addEventListener("click", function (e) {
      var b = e.target && e.target.closest ? e.target.closest("button") : null;
      if (!b) return;
      var act = b.getAttribute("data-zmap-act");
      if (act === "in") map.zoomIn({ duration: 350 });
      else if (act === "out") map.zoomOut({ duration: 350 });
      else if (act === "reset" && onReset) onReset();
    });
    host.appendChild(ctrls);
  }

  function makeMarkerEl(name, active) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "zoiris-map-marker";
    btn.setAttribute("aria-label", "Focus aerial satellite map on " + name);
    btn.setAttribute("data-active", active ? "true" : "false");
    btn.innerHTML =
      '<span class="zoiris-map-marker__dot-wrap">' +
      '<span class="zoiris-map-marker__pulse"></span>' +
      '<span class="zoiris-map-marker__core"></span>' +
      "</span>" +
      '<span class="zoiris-map-marker__label">' + name + "</span>";
    return btn;
  }

  function initHomeExplorer(host, areasSec) {
    if (!host || host.getAttribute("data-zsat-mounted") === "1") return;
    host.setAttribute("data-zsat-mounted", "1");

    var isMob = window.innerWidth < 768;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var map = null;
    var fallbackFrame = null;
    var markerEls = {};
    var extraMarker = null;

    function updateCard(name, badge, href, coordsText) {
      var titleEl = document.getElementById("z-map-dest-title");
      var badgeEl = document.getElementById("z-map-dest-badge");
      var coordEl = document.getElementById("z-map-dest-coords");
      var linkEl = document.getElementById("z-map-dest-link");
      var extEl = document.getElementById("z-map-ext-link");
      if (titleEl && name) titleEl.textContent = name;
      if (badgeEl && badge) badgeEl.textContent = badge;
      if (coordEl && coordsText) coordEl.textContent = "Selected Destination · " + coordsText;
      if (linkEl && href) linkEl.setAttribute("href", href);
      if (extEl && name) extEl.setAttribute("href", "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(name + ", AL"));
    }

    function setActiveMarker(name) {
      for (var k in markerEls) {
        if (Object.prototype.hasOwnProperty.call(markerEls, k)) {
          markerEls[k].setAttribute("data-active", k === name ? "true" : "false");
        }
      }
    }

    function flyToDest(lat, lng, zoom, name, badge, href, coordsText, bearing) {
      updateCard(name, badge || "Verified Service Area", href, coordsText || formatCoords(lat, lng));
      if (map) {
        if (!markerEls[name] && window.maplibregl) {
          if (extraMarker) extraMarker.remove();
          var exEl = makeMarkerEl(name, true);
          extraMarker = new window.maplibregl.Marker({ element: exEl, anchor: "left" }).setLngLat([lng, lat]).addTo(map);
        } else if (extraMarker) {
          extraMarker.remove();
          extraMarker = null;
        }
        setActiveMarker(name);
        map.flyTo({
          center: [lng, lat],
          zoom: zoom || 12.8,
          pitch: isMob ? 44 : 56,
          bearing: typeof bearing === "number" ? bearing : -10,
          duration: reduce ? 0 : 1350,
          essential: true
        });
      } else if (fallbackFrame) {
        fallbackFrame.src = "https://maps.google.com/maps?q=" + encodeURIComponent(lat + "," + lng) + "&t=k&z=" + Math.round(zoom || 13) + "&ie=UTF8&iwloc=&output=embed";
      }
    }

    function resetOverview() {
      updateCard("Mobile Bay & Baldwin County", "Confirmed Service Region", "/locations/", "30.6550° N, 88.0150° W");
      setActiveMarker("Mobile");
      if (extraMarker) { extraMarker.remove(); extraMarker = null; }
      if (map) {
        map.flyTo({
          center: OVERVIEW.center,
          zoom: isMob ? OVERVIEW.mobZoom : OVERVIEW.zoom,
          pitch: isMob ? OVERVIEW.mobPitch : OVERVIEW.pitch,
          bearing: OVERVIEW.bearing,
          duration: reduce ? 0 : 1200,
          essential: true
        });
      } else if (fallbackFrame) {
        fallbackFrame.src = "https://maps.google.com/maps?q=30.6550%2C-88.0150&t=k&z=11&ie=UTF8&iwloc=&output=embed";
      }
    }

    // Bind controls & destination pills to the live 3D map
    var resetBtn = document.getElementById("z-home-map-reset");
    if (resetBtn) resetBtn.addEventListener("click", resetOverview);

    if (areasSec) {
      areasSec.querySelectorAll("[data-map-tab]").forEach(function (tab) {
        tab.addEventListener("click", function () {
          var key = tab.getAttribute("data-map-tab");
          var v = REGION_VIEWS[key];
          if (map && v) {
            map.flyTo({
              center: v.center,
              zoom: isMob ? Math.max(8.8, v.zoom - 0.8) : v.zoom,
              pitch: isMob ? 42 : 52,
              bearing: v.bearing,
              duration: reduce ? 0 : 1250,
              essential: true
            });
          }
        });
      });

      areasSec.querySelectorAll("[data-map-dest]").forEach(function (pill) {
        pill.addEventListener("click", function () {
          var lat = parseFloat(pill.getAttribute("data-lat"));
          var lng = parseFloat(pill.getAttribute("data-lng"));
          var zoom = parseFloat(pill.getAttribute("data-zoom") || "13");
          if (isNaN(lat) || isNaN(lng)) return;
          flyToDest(
            lat, lng, Math.min(14.2, zoom),
            pill.getAttribute("data-name"),
            pill.getAttribute("data-badge"),
            pill.getAttribute("data-href"),
            pill.getAttribute("data-coords")
          );
        });
      });
    }

    if (!hasWebGL()) {
      fallbackFrame = mountGoogleFallback(host, 30.655, -88.015, 11);
      return;
    }

    loadMapLibre().then(function (ml) {
      host.innerHTML = "";
      var canvasWrap = document.createElement("div");
      canvasWrap.className = "h-full w-full";
      canvasWrap.setAttribute("aria-label", "Interactive 3D aerial satellite map of Mobile Bay and Baldwin County service areas");
      host.appendChild(canvasWrap);

      map = new ml.Map({
        container: canvasWrap,
        center: OVERVIEW.center,
        zoom: isMob ? OVERVIEW.mobZoom : OVERVIEW.zoom,
        pitch: isMob ? OVERVIEW.mobPitch : OVERVIEW.pitch,
        bearing: OVERVIEW.bearing,
        minZoom: 8.2,
        maxZoom: 16.5,
        maxPitch: 62,
        scrollZoom: false,
        dragRotate: true,
        attributionControl: { compact: true },
        style: createStyle(isMob)
      });

      addZoomControls(host, map, resetOverview);

      map.on("load", function () {
        map.addSource("zoiris-aerial-arcs", { type: "geojson", data: buildArcsGeoJSON() });
        map.addLayer({
          id: "zoiris-aerial-arcs-glow",
          type: "line",
          source: "zoiris-aerial-arcs",
          paint: { "line-color": "#38BDF8", "line-width": 4.2, "line-blur": 4, "line-opacity": 0.38 }
        });
        map.addLayer({
          id: "zoiris-aerial-arcs-core",
          type: "line",
          source: "zoiris-aerial-arcs",
          paint: {
            "line-color": ["case", ["get", "core"], "#38BDF8", "#8B5CF6"],
            "line-width": 1.6,
            "line-opacity": 0.88,
            "line-dasharray": [2, 1.5]
          }
        });

        LOCATIONS.forEach(function (loc) {
          var el = makeMarkerEl(loc.name, loc.name === "Mobile");
          markerEls[loc.name] = el;
          el.addEventListener("click", function (ev) {
            ev.stopPropagation();
            flyToDest(loc.lat, loc.lng, loc.zoom, loc.name, loc.badge, loc.href, formatCoords(loc.lat, loc.lng), loc.bearing);
          });
          new ml.Marker({ element: el, anchor: "left" }).setLngLat([loc.lng, loc.lat]).addTo(map);
        });
      });

      map.on("error", function () {
        if (!host.querySelector("canvas")) {
          fallbackFrame = mountGoogleFallback(host, 30.655, -88.015, 11);
        }
      });
    }).catch(function () {
      fallbackFrame = mountGoogleFallback(host, 30.655, -88.015, 11);
    });
  }

  function initCityMap(btn) {
    if (!btn) return;
    var host = btn.closest(".relative");
    if (!host || host.getAttribute("data-zsat-mounted") === "1") return;
    host.setAttribute("data-zsat-mounted", "1");

    var lat = parseFloat(btn.getAttribute("data-lat") || "30.6954");
    var lng = parseFloat(btn.getAttribute("data-lng") || "-88.0399");
    var zoom = parseFloat(btn.getAttribute("data-zoom") || "12.8");
    var h1 = document.querySelector("h1");
    var label = (btn.getAttribute("data-label") || (document.title.split("|")[0] || "Service Territory")).replace(/Cleaning Services in /i, "").trim();
    if (label.length > 26 && h1) {
      var spans = h1.querySelectorAll("span");
      label = (spans.length > 1 ? spans[1].textContent : h1.textContent).replace(/^in\s+/i, "").replace(/,\s*Alabama$/i, "").trim();
    }

    if (!hasWebGL()) {
      mountGoogleFallback(host, lat, lng, Math.round(zoom));
      return;
    }

    var isMob = window.innerWidth < 768;
    loadMapLibre().then(function (ml) {
      host.innerHTML = "";
      var canvasWrap = document.createElement("div");
      canvasWrap.className = "h-full w-full";
      canvasWrap.setAttribute("aria-label", "Interactive 3D aerial satellite map of " + label);
      host.appendChild(canvasWrap);

      var map = new ml.Map({
        container: canvasWrap,
        center: [lng, lat],
        zoom: isMob ? Math.max(10.5, zoom - 0.7) : zoom,
        pitch: isMob ? 42 : 54,
        bearing: -12,
        minZoom: 8.5,
        maxZoom: 16.5,
        maxPitch: 62,
        scrollZoom: false,
        dragRotate: true,
        attributionControl: { compact: true },
        style: createStyle(isMob)
      });

      addZoomControls(host, map, null);

      map.on("load", function () {
        var mainEl = makeMarkerEl(label || "Zoiris Service Area", true);
        new ml.Marker({ element: mainEl, anchor: "left" }).setLngLat([lng, lat]).addTo(map);
        LOCATIONS.forEach(function (loc) {
          var dLat = Math.abs(loc.lat - lat);
          var dLng = Math.abs(loc.lng - lng);
          if ((dLat > 0.015 || dLng > 0.015) && dLat < 0.25 && dLng < 0.3) {
            var el = makeMarkerEl(loc.name, false);
            el.addEventListener("click", function () { window.location.href = loc.href; });
            new ml.Marker({ element: el, anchor: "left" }).setLngLat([loc.lng, loc.lat]).addTo(map);
          }
        });
      });
    }).catch(function () {
      mountGoogleFallback(host, lat, lng, Math.round(zoom));
    });
  }

  window.zoirisInitSatellite = {
    home: initHomeExplorer,
    city: initCityMap
  };
})();
