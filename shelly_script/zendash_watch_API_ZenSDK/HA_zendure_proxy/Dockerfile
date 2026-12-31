ARG BUILD_FROM
FROM $BUILD_FROM

# tzdata: der Zeitplan richtet sich nach der Ortszeit (TZ von Home Assistant)
RUN apk add --no-cache python3 tzdata

COPY zendure_proxy.py /zendure_proxy.py
COPY ts_bridge.py /ts_bridge.py
COPY zeitplan.py /zeitplan.py
COPY preise.py /preise.py
COPY statistik.py /statistik.py
# Speicherkonsole (ab 9.4.0); zen_konsole.py ist eine Kopie aus shelly_script/zen_konsole
COPY konsole.py /konsole.py
COPY zen_konsole.py /zen_konsole.py
# Log-Auswertung fuer die Berichtsstatistik (ab 8.10.0), nur Standardbibliothek
COPY auswertung/ /auswertung/
COPY zendure-dashboard-neu.html /zendure-dashboard-neu.html

COPY run.sh /etc/services.d/zendure_proxy/run
RUN chmod a+x /etc/services.d/zendure_proxy/run