import React, { useEffect, useMemo, useState } from 'react';
import api from '../services/api';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from '../store/useFarmStore';
import { FiPlus, FiX, FiAlertTriangle, FiCheckCircle, FiInfo, FiDroplet, FiClock } from 'react-icons/fi';
import { RiFlaskLine, RiTestTubeLine } from 'react-icons/ri';
import { useT, useTx } from '../i18n';

// Spray Planner: official CIB&RC registered uses for a crop and its pests (per acre, per tank,
// waiting period), and a tank-mix compatibility check. Every number comes from the backend; this
// page only displays it.

// English verdict labels from the tank-mix engine (registry.py VERDICT_TEXT and finding labels) -> keys.
const FINDING_KEYS = {
  'Do not mix': 'do_not_mix',
  'Avoid mixing': 'avoid',
  'Mix only after a jar test': 'test_first',
  'Generally compatible — still do a jar test': 'generally_compatible',
  'Legal restriction': 'legal',
  'Crop not recognised': 'cropUnknown',
  'Check the label for this crop': 'checkLabel',
  'Documented combination': 'documented',
  'Water quality': 'water',
  'Registered ready-mix exists': 'readyMix',
};

const SOIL_TYPES = ['', 'Black', 'Alluvial', 'Red', 'Sandy', 'Clay', 'Laterite', 'Saline / Alkaline'];
const TANKS = [15, 16, 20, 100, 200];
const cropLabel = (c) => c[0].toUpperCase() + c.slice(1);
const VERDICT_STYLE = {
  do_not_mix: { color: 'var(--danger-500)', icon: <FiAlertTriangle /> },
  avoid: { color: 'var(--danger-500)', icon: <FiAlertTriangle /> },
  test_first: { color: 'var(--accent-500)', icon: <FiInfo /> },
  generally_compatible: { color: 'var(--primary-500)', icon: <FiCheckCircle /> },
};

const cell = { padding: '6px 8px', borderBottom: '1px solid var(--border-primary)', fontSize: 'var(--text-xs)', verticalAlign: 'top' };
const head = { ...cell, fontWeight: 700, textAlign: 'left', color: 'var(--text-secondary)' };

const ListInput = ({ id, label, items, setItems, max, placeholder }) => {
  const t = useT();
  return (
  <div className="input-group">
    <label className="input-label" htmlFor={`${id}-0`}>{label}</label>
    {items.map((value, i) => (
      <div key={i} style={{ display: 'flex', gap: 'var(--space-2)', marginBottom: 'var(--space-2)' }}>
        <input
          id={`${id}-${i}`}
          className="input"
          value={value}
          maxLength={100}
          placeholder={placeholder[i] || placeholder[0]}
          onChange={(e) => setItems(items.map((v, j) => (j === i ? e.target.value : v)))}
        />
        {items.length > (id === 'product' ? 2 : 1) && (
          <button type="button" className="btn btn-ghost btn-sm" aria-label={t('sprayPlanner.remove', { label, n: i + 1 })}
            onClick={() => setItems(items.filter((_, j) => j !== i))}><FiX /></button>
        )}
      </div>
    ))}
    {items.length < max && (
      <button type="button" className="btn btn-secondary btn-sm" onClick={() => setItems([...items, ''])}>
        <FiPlus /> {t('sprayPlanner.addAnother')}
      </button>
    )}
  </div>
  );
};

const OptionTable = ({ options, tankLitres }) => {
  const t = useT();
  // The 'as printed' notes and dose-check codes are engine text; product names, crop/target as listed,
  // quantities and page numbers stay exactly as on the official list.
  const noteTexts = useMemo(() => options.flatMap((o) => [o.note ?? '', o.dose_check ?? '']), [options]);
  const noteOut = useTx(noteTexts);
  return (
  <div style={{ overflowX: 'auto' }}>
    <table style={{ width: '100%', borderCollapse: 'collapse' }}>
      <thead>
        <tr>
          <th style={head}>{t('sprayPlanner.table.product')}</th>
          <th style={head}>{t('sprayPlanner.table.perAcre')}</th>
          <th style={head}>{t('sprayPlanner.table.yourArea')}</th>
          <th style={head}>{t('sprayPlanner.table.perTank', { n: tankLitres })}</th>
          <th style={head}>{t('sprayPlanner.table.waterPerAcre')}</th>
          <th style={head}>{t('sprayPlanner.table.waitingDays')}</th>
          <th style={head}>{t('sprayPlanner.table.doseCheck')}</th>
        </tr>
      </thead>
      <tbody>
        {options.map((o, idx) => {
          const q = o.quantities || {};
          const printed = o.as_printed || {};
          return (
            <tr key={`${o.product}-${o.source_page}`}>
              <td style={cell}>
                <strong>{o.product}</strong>
                {o.ready_mix && <span className="badge badge-info" style={{ marginLeft: 6 }}>{t('sprayPlanner.readyMix')}</span>}
                <div style={{ color: 'var(--text-tertiary)' }}>{t('sprayPlanner.listedFor')} {o.crop_on_list} — {o.target_on_list}</div>
                {o.note && <div style={{ color: 'var(--accent-500)' }}>{noteOut[idx * 2]}</div>}
              </td>
              <td style={cell}>{q.per_acre || (q.per_litre ? t('sprayPlanner.perLitre', { v: q.per_litre }) : t('sprayPlanner.perHaLabel', { v: printed.formulation_per_ha || '—' }))}</td>
              <td style={cell}>{q.for_your_area || '—'}</td>
              <td style={cell}><strong>{q.per_tank || '—'}</strong></td>
              <td style={cell}>{q.spray_water_per_acre || '—'}</td>
              <td style={cell}>{o.waiting_period_days ?? printed.waiting_period ?? '—'}</td>
              <td style={cell}>
                <span className={`badge ${o.dose_check === 'verified' ? 'badge-success' : 'badge-warning'}`}>
                  {o.dose_check === 'verified' ? t('sprayPlanner.crossChecked') : noteOut[idx * 2 + 1]}
                </span>
                <div style={{ color: 'var(--text-tertiary)' }}>{t('sprayPlanner.page', { n: o.source_page })}</div>
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  </div>
  );
};

export const SprayPlanner = () => {
  const t = useT();
  const [crops, setCrops] = useState([]);
  const [source, setSource] = useState(null);
  // Start from the selected farm's recorded area and pH, when it has them.
  const [form, setForm] = useState(() => {
    const farm = useFarmStore.getState().activeFarm;
    const ph = farm?.soil_ph;
    const validPh = typeof ph === 'number' && ph >= 3 && ph <= 10; // the planner accepts pH 3–10
    return { crop: '', area_acres: farm?.area_acres || 1, tank_litres: 15, soil_type: '', soil_ph: validPh ? ph : '' };
  });
  const [problems, setProblems] = useState(['']);
  const [plan, setPlan] = useState(null);
  const [planning, setPlanning] = useState(false);
  const [mixCrop, setMixCrop] = useState('');
  const [products, setProducts] = useState(['', '']);
  const [mix, setMix] = useState(null);
  const [mixing, setMixing] = useState(false);

  useEffect(() => {
    api.get('/treatment/registered-crops')
      .then((res) => { setCrops(res.data.crops || []); setSource(res.data.source || null); })
      .catch((err) => toast.error(getErrorMessage(err, t('sprayPlanner.loadCropsFailed'))));
    // eslint-disable-next-line react-hooks/exhaustive-deps -- load once on mount; t only words the error toast
  }, []);

  const update = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const submitPlan = async (e) => {
    e.preventDefault();
    const list = problems.map((p) => p.trim()).filter(Boolean);
    if (!form.crop || list.length === 0) {
      toast.error(t('sprayPlanner.needCropProblem'));
      return;
    }
    setPlanning(true);
    setPlan(null);
    try {
      const body = {
        crop: form.crop,
        problems: list,
        area_acres: Number(form.area_acres) || 1,
        tank_litres: Number(form.tank_litres) || 15,
        soil_type: form.soil_type || null,
        soil_ph: form.soil_ph === '' ? null : Number(form.soil_ph),
      };
      const res = await api.post('/treatment/spray-plan', body);
      setPlan(res.data);
      if (!mixCrop) setMixCrop(form.crop);
    } catch (err) {
      toast.error(getErrorMessage(err, t('sprayPlanner.planFailed')));
    } finally {
      setPlanning(false);
    }
  };

  const submitMix = async (e) => {
    e.preventDefault();
    const list = products.map((p) => p.trim()).filter(Boolean);
    if (list.length < 2) {
      toast.error(t('sprayPlanner.needTwo'));
      return;
    }
    setMixing(true);
    setMix(null);
    try {
      const res = await api.post('/treatment/mix-check', { products: list, crop: mixCrop || null });
      setMix(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, t('sprayPlanner.mixFailed')));
    } finally {
      setMixing(false);
    }
  };

  const verdictStyle = mix ? VERDICT_STYLE[mix.verdict_code] || VERDICT_STYLE.test_first : null;
  // Verdicts are safety statements: shown from hand-written labels (never machine translated).
  const verdictLabel = (text) => (FINDING_KEYS[text] ? t(`sprayPlanner.verdicts.${FINDING_KEYS[text]}`) : text);

  // Engine text translated in one batch: crop names, soil advice, rules, the mix verdict, findings,
  // mixing order, jar-test steps. Product names, doses, page numbers and source titles stay as printed.
  const engineTexts = useMemo(() => {
    const list = crops.map(cropLabel);
    if (plan) {
      list.push(plan.crop, plan.soil?.ph?.status, plan.soil?.ph?.advice, plan.soil?.crop_soil_preference,
        plan.soil?.soil_type_given, ...(plan.rules || []));
    }
    if (mix) {
      list.push(mix.mixing_order?.general_order, mix.mixing_order?.note,
        ...(mix.jar_test || []), ...(mix.general_rules || []));
      for (const f of mix.findings || []) list.push(f.reason);
      for (const r of mix.ready_mixes || []) list.push(r.crop);
    }
    return list.map((x) => x ?? '');
  }, [crops, plan, mix]);
  const engineOut = useTx(engineTexts);
  const txMap = new Map(engineTexts.map((x, i) => [x, engineOut[i]]));
  const tx = (x) => (x ? txMap.get(x) ?? x : x);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      <div>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800 }}>
          {t('sprayPlanner.title')}
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: 4 }}>
          {t('sprayPlanner.subtitle')}
          {source && <> {t('sprayPlanner.sourceLine', { source: source.source, edition: source.edition })}</>}
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(280px, 360px) 1fr', gap: 'var(--space-6)', alignItems: 'flex-start' }}>
        <form className="card" onSubmit={submitPlan} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', gap: 8, alignItems: 'center' }}>
            <RiFlaskLine style={{ color: 'var(--primary-500)' }} /> {t('sprayPlanner.planTitle')}
          </h2>
          <div className="input-group">
            <label className="input-label" htmlFor="crop">{t('sprayPlanner.crop')}</label>
            <select id="crop" name="crop" className="input" value={form.crop} onChange={update} required>
              <option value="">{t('sprayPlanner.chooseCrop')}</option>
              {crops.map((c) => <option key={c} value={c}>{tx(cropLabel(c))}</option>)}
            </select>
          </div>
          <ListInput id="problem" label={t('sprayPlanner.problemLabel')} items={problems} setItems={setProblems} max={3}
            placeholder={[t('sprayPlanner.problemPh1'), t('sprayPlanner.problemPh2'), t('sprayPlanner.problemPh3')]} />
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
            <div className="input-group">
              <label className="input-label" htmlFor="area_acres">{t('sprayPlanner.area')}</label>
              <input id="area_acres" name="area_acres" type="number" min="0.01" max="10000" step="0.01"
                className="input" value={form.area_acres} onChange={update} />
            </div>
            <div className="input-group">
              <label className="input-label" htmlFor="tank_litres">{t('sprayPlanner.tank')}</label>
              <select id="tank_litres" name="tank_litres" className="input" value={form.tank_litres} onChange={update}>
                {TANKS.map((n) => <option key={n} value={n}>{t('sprayPlanner.tankOption', { n })}</option>)}
              </select>
            </div>
            <div className="input-group">
              <label className="input-label" htmlFor="soil_type">{t('sprayPlanner.soilType')}</label>
              <select id="soil_type" name="soil_type" className="input" value={form.soil_type} onChange={update}>
                {SOIL_TYPES.map((s) => <option key={s} value={s}>{s ? t(`sprayPlanner.soilTypes.${s}`) : '—'}</option>)}
              </select>
            </div>
            <div className="input-group">
              <label className="input-label" htmlFor="soil_ph">{t('sprayPlanner.soilPh')}</label>
              <input id="soil_ph" name="soil_ph" type="number" min="3" max="10" step="0.1" className="input"
                value={form.soil_ph} onChange={update} />
            </div>
          </div>
          <button type="submit" className="btn btn-primary" disabled={planning}>
            {planning ? <span className="spinner" /> : t('sprayPlanner.showProducts')}
          </button>
        </form>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {!plan && !planning && (
            <div className="card" style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
              {t('sprayPlanner.planEmpty')}
            </div>
          )}
          {plan && (
            <>
              {plan.soil && (
                <div className="card" style={{ fontSize: 'var(--text-sm)' }}>
                  <strong>{t('sprayPlanner.soil')}</strong>
                  {plan.soil.ph && <div>pH {plan.soil.ph.value}: <strong>{tx(plan.soil.ph.status)}</strong> — {tx(plan.soil.ph.advice)}</div>}
                  {plan.soil.crop_soil_preference && <div>{t('sprayPlanner.cropPrefers', { crop: tx(plan.crop) })} {tx(plan.soil.crop_soil_preference)}</div>}
                  {plan.soil.soil_type_given && <div>{t('sprayPlanner.yourSoil')} {tx(plan.soil.soil_type_given)}</div>}
                </div>
              )}
              {plan.by_problem.map((b) => (
                <div key={b.problem} className="card">
                  <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700 }}>
                    {t('sprayPlanner.problemHeading', { problem: b.problem, crop: tx(plan.crop), count: b.registered_options_found })}
                  </h3>
                  <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', margin: '4px 0 8px' }}>
                    {t('sprayPlanner.showing', { count: b.options.length })}
                  </p>
                  {b.options.length ? <OptionTable options={b.options} tankLitres={plan.tank_litres} />
                    : <p style={{ fontSize: 'var(--text-sm)' }}>{t('sprayPlanner.noProduct', { crop: tx(plan.crop) })}</p>}
                </div>
              ))}
              {plan.registered_ready_mixes_covering_several?.length > 0 && (
                <div className="card">
                  <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700 }}>{t('sprayPlanner.readyMixSeveral')}</h3>
                  <OptionTable options={plan.registered_ready_mixes_covering_several} tankLitres={plan.tank_litres} />
                </div>
              )}
              <div className="card" style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                <div style={{ display: 'flex', gap: 6, alignItems: 'center', fontWeight: 700 }}><FiDroplet /> {t('sprayPlanner.howToUse')}</div>
                <ul style={{ paddingLeft: 18, marginTop: 4 }}>
                  <li>{t('sprayPlanner.perTankRule')}</li>
                  {plan.rules.map((r) => <li key={r}>{tx(r)}</li>)}
                </ul>
                <div style={{ display: 'flex', gap: 6, alignItems: 'center', marginTop: 6 }}><FiClock /> {plan.source}</div>
              </div>
            </>
          )}
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(280px, 360px) 1fr', gap: 'var(--space-6)', alignItems: 'flex-start' }}>
        <form className="card" onSubmit={submitMix} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', gap: 8, alignItems: 'center' }}>
            <RiTestTubeLine style={{ color: 'var(--primary-500)' }} /> {t('sprayPlanner.mixTitle')}
          </h2>
          <ListInput id="product" label={t('sprayPlanner.productsLabel')} items={products} setItems={setProducts}
            max={5} placeholder={[t('sprayPlanner.productPh1'), t('sprayPlanner.productPh2'), t('sprayPlanner.productPh3')]} />
          <div className="input-group">
            <label className="input-label" htmlFor="mix-crop">{t('sprayPlanner.mixCrop')}</label>
            <select id="mix-crop" className="input" value={mixCrop} onChange={(e) => setMixCrop(e.target.value)}>
              <option value="">—</option>
              {crops.map((c) => <option key={c} value={c}>{tx(cropLabel(c))}</option>)}
            </select>
          </div>
          <button type="submit" className="btn btn-primary" disabled={mixing}>
            {mixing ? <span className="spinner" /> : t('sprayPlanner.checkMix')}
          </button>
        </form>

        <div>
          {mix ? (
            <div className="card" style={{ border: `1px solid ${verdictStyle.color}`, display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <h3 style={{ color: verdictStyle.color, fontWeight: 800, display: 'flex', gap: 8, alignItems: 'center' }}>
                {verdictStyle.icon} {mix.verdict_code ? t(`sprayPlanner.verdicts.${mix.verdict_code}`) : verdictLabel(mix.verdict)}
              </h3>
              <ul style={{ paddingLeft: 18, fontSize: 'var(--text-sm)', display: 'flex', flexDirection: 'column', gap: 4 }}>
                {mix.findings.map((f, i) => (
                  <li key={i}><strong>{verdictLabel(f.verdict)}:</strong> {tx(f.reason)} <em style={{ color: 'var(--text-tertiary)' }}>({f.source})</em></li>
                ))}
              </ul>
              {mix.ready_mixes?.length > 0 && (
                <div style={{ fontSize: 'var(--text-sm)' }}>
                  <strong>{t('sprayPlanner.readyMixes')}</strong>
                  <ul style={{ paddingLeft: 18 }}>
                    {mix.ready_mixes.map((r) => <li key={`${r.product}-${r.crop}`}>{r.product} — {tx(r.crop)} ({t('sprayPlanner.page', { n: r.source_page })})</li>)}
                  </ul>
                </div>
              )}
              <div style={{ fontSize: 'var(--text-sm)' }}>
                <strong>{t('sprayPlanner.mixingOrder')}</strong>{' '}
                {mix.mixing_order.your_products_in_order.length > 0 && <>{mix.mixing_order.your_products_in_order.join(' → ')}. </>}
                {tx(mix.mixing_order.general_order)}. {tx(mix.mixing_order.note)}
              </div>
              <div style={{ fontSize: 'var(--text-sm)' }}>
                <strong>{t('sprayPlanner.jarTest')}</strong>
                <ol style={{ paddingLeft: 18 }}>{mix.jar_test.map((s) => <li key={s}>{tx(s)}</li>)}</ol>
              </div>
              <ul style={{ paddingLeft: 18, fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                {mix.general_rules.map((r) => <li key={r}>{tx(r)}</li>)}
              </ul>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>
                {t('sprayPlanner.sources')} {mix.sources.map((s) => `${s.title}${s.pages ? ` (${t('sprayPlanner.pages', { pages: s.pages })})` : ''}${s.edition ? ` (${t('sprayPlanner.asOn', { edition: s.edition })})` : ''}`).join('; ')}.
                {' '}{t('sprayPlanner.noMixSafe')}
              </div>
            </div>
          ) : (
            <div className="card" style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
              {t('sprayPlanner.mixEmpty')}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
