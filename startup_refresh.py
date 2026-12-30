"""Manual MetDesk refresh pipeline; loading/reloading the app never calls it."""
import backend
import history
import country_view
import refresh_scope


def collect(report_date):
    with backend.refresh_transaction():
        if not refresh_scope.includes('magma'):
            # The legacy primary collector fetches MAGMA too. Start with the
            # same blank generation schema instead; history fetches exact EC
            # issues and reuses any already cached other-model country arrays.
            import solar
            path=country_view.collect(history.collect(backend.save_snapshot(solar.seed(report_date,'wind'))))
            data=backend.load_snapshot(path)
            if not history.usable_runs(data):raise RuntimeError('No verified EC ENS wind forecasts available')
            data['seasonalNorm']=data.get('countryClimate',{}).get('GB_met_emb',{})
            climate=data.get('countryClimate',{});empty=[None]*len(data['dates'])
            data['regions']['nwe']['seasonalNorm']={'values':backend.engine('run_weather').sum_country_values([climate.get(c,{}).get('values',empty) for c in sorted(backend.COUNTRIES)])}
            return backend.save_snapshot(data)
        return country_view.collect(history.collect(backend.collect_live(report_date)))
