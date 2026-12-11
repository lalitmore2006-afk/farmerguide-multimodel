import React, { useEffect, useState } from 'react';
import api from '../services/api';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from '../store/useFarmStore';
import { FiPlus, FiX, FiAlertTriangle, FiCheckCircle, FiInfo, FiDroplet, FiClock } from 'react-icons/fi';
import { RiFlaskLine, RiTestTubeLine } from 'react-icons/ri';

// Spray Planner: official CIB&RC registered uses for a crop and its pests (per acre, per tank,
// waiting period), and a tank-mix compatibility check. Every number comes from the backend; this
// page only displays it.

const SOIL_TYPES = ['', 'Black', 'Alluvial', 'Red', 'Sandy', 'Clay', 'Laterite', 'Saline / Alkaline'];
const TANKS = [15, 16, 20, 100, 200];
const VERDICT_STYLE = {
  do_not_mix: { color: 'var(--danger-500)', icon: <FiAlertTriangle /> },
  avoid: { color: 'var(--danger-500)', icon: <FiAlertTriangle /> },
  test_first: { color: 'var(--accent-500)', icon: <FiInfo /> },
  generally_compatible: { color: 'var(--primary-500)', icon: <FiCheckCircle /> },
};

const cell = { padding: '6px 8px', borderBottom: '1px solid var(--border-primary)', fontSize: 'var(--text-xs)', verticalAlign: 'top' };
const head = { ...cell, fontWeight: 700, textAlign: 'left', color: 'var(--text-secondary)' };

const ListInput = ({ id, label, items, setItems, max, placeholder }) => (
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
          <button type="button" className="btn btn-ghost btn-sm" aria-label={`Remove ${label} ${i + 1}`}
            onClick={() => setItems(items.filter((_, j) => j !== i))}><FiX /></button>
        )}
      </div>
    ))}
    {items.length < max && (
      <button type="button" className="btn btn-secondary btn-sm" onClick={() => setItems([...items, ''])}>
        <FiPlus /> Add another
      </button>
    )}
  </div>
);

const OptionTable = ({ options, tankLitres }) => (
  <div style={{ overflowX: 'auto' }}>
    <table style={{ width: '100%', borderCollapse: 'collapse' }}>
      <thead>
        <tr>
          <th style={head}>Registered product</th>
          <th style={head}>Per acre</th>
          <th style={head}>Your area</th>
          <th style={head}>Per {tankLitres} L tank</th>
          <th style={head}>Water / acre</th>
          <th style={head}>Waiting days</th>
          <th style={head}>Dose check</th>
        </tr>
      </thead>
      <tbody>
        {options.map((o) => {
          const q = o.quantities || {};
          const printed = o.as_printed || {};
          return (
            <tr key={`${o.product}-${o.source_page}`}>
              <td style={cell}>
                <strong>{o.product}</strong>
                {o.ready_mix && <span className="badge badge-info" style={{ marginLeft: 6 }}>ready-mix</span>}
                <div style={{ color: 'var(--text-tertiary)' }}>Listed for: {o.crop_on_list} — {o.target_on_list}</div>
                {o.note && <div style={{ color: 'var(--accent-500)' }}>{o.note}</div>}
              </td>
              <td style={cell}>{q.per_acre || (q.per_litre ? `${q.per_litre} per litre` : `${printed.formulation_per_ha || '—'} per ha (label)`)}</td>
              <td style={cell}>{q.for_your_area || '—'}</td>
              <td style={cell}><strong>{q.per_tank || '—'}</strong></td>
              <td style={cell}>{q.spray_water_per_acre || '—'}</td>
              <td style={cell}>{o.waiting_period_days ?? printed.waiting_period ?? '—'}</td>
              <td style={cell}>
                <span className={`badge ${o.dose_check === 'verified' ? 'badge-success' : 'badge-warning'}`}>
                  {o.dose_check === 'verified' ? 'cross-checked' : o.dose_check}
                </span>
                <div style={{ color: 'var(--text-tertiary)' }}>p. {o.source_page}</div>
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  </div>
);

export const SprayPlanner = () => {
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
      .catch((err) => toast.error(getErrorMessage(err, 'Could not load the registered crop list')));
  }, []);

  const update = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const submitPlan = async (e) => {
    e.preventDefault();
    const list = problems.map((p) => p.trim()).filter(Boolean);
    if (!form.crop || list.length === 0) {
      toast.error('Choose a crop and enter at least one pest, disease or "weeds".');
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
      toast.error(getErrorMessage(err, 'Could not build the spray plan'));
    } finally {
      setPlanning(false);
    }
  };

  const submitMix = async (e) => {
    e.preventDefault();
    const list = products.map((p) => p.trim()).filter(Boolean);
    if (list.length < 2) {
      toast.error('Enter at least two products to check.');
      return;
    }
    setMixing(true);
    setMix(null);
    try {
      const res = await api.post('/treatment/mix-check', { products: list, crop: mixCrop || null });
      setMix(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not check this mix'));
    } finally {
      setMixing(false);
    }
  };

  const verdictStyle = mix ? VERDICT_STYLE[mix.verdict_code] || VERDICT_STYLE.test_first : null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      <div>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800 }}>
          Spray Planner & Tank-Mix Check
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: 4 }}>
          Officially registered pesticides for your crop and pests, with the amount per acre and per spray tank,
          and a check before you mix products in one tank.
          {source && <> Source: {source.source}, as on {source.edition}.</>}
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(280px, 360px) 1fr', gap: 'var(--space-6)', alignItems: 'flex-start' }}>
        <form className="card" onSubmit={submitPlan} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', gap: 8, alignItems: 'center' }}>
            <RiFlaskLine style={{ color: 'var(--primary-500)' }} /> Your crop and problem
          </h2>
          <div className="input-group">
            <label className="input-label" htmlFor="crop">Crop</label>
            <select id="crop" name="crop" className="input" value={form.crop} onChange={update} required>
              <option value="">Choose a crop…</option>
              {crops.map((c) => <option key={c} value={c}>{c[0].toUpperCase() + c.slice(1)}</option>)}
            </select>
          </div>
          <ListInput id="problem" label="Pest, disease or weeds" items={problems} setItems={setProblems} max={3}
            placeholder={['e.g. whitefly', 'e.g. pink bollworm', 'e.g. weeds']} />
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
            <div className="input-group">
              <label className="input-label" htmlFor="area_acres">Area (acres)</label>
              <input id="area_acres" name="area_acres" type="number" min="0.01" max="10000" step="0.01"
                className="input" value={form.area_acres} onChange={update} />
            </div>
            <div className="input-group">
              <label className="input-label" htmlFor="tank_litres">Spray tank</label>
              <select id="tank_litres" name="tank_litres" className="input" value={form.tank_litres} onChange={update}>
                {TANKS.map((t) => <option key={t} value={t}>{t} litres</option>)}
              </select>
            </div>
            <div className="input-group">
              <label className="input-label" htmlFor="soil_type">Soil type (optional)</label>
              <select id="soil_type" name="soil_type" className="input" value={form.soil_type} onChange={update}>
                {SOIL_TYPES.map((s) => <option key={s} value={s}>{s || '—'}</option>)}
              </select>
            </div>
            <div className="input-group">
              <label className="input-label" htmlFor="soil_ph">Soil pH (optional)</label>
              <input id="soil_ph" name="soil_ph" type="number" min="3" max="10" step="0.1" className="input"
                value={form.soil_ph} onChange={update} />
            </div>
          </div>
          <button type="submit" className="btn btn-primary" disabled={planning}>
            {planning ? <span className="spinner" /> : 'Show registered products & doses'}
          </button>
        </form>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {!plan && !planning && (
            <div className="card" style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
              Choose a crop and type the pest, disease or "weeds". You will see every officially registered
              product for it, the amount for your area and for one spray tank, and the days to wait before harvest.
            </div>
          )}
          {plan && (
            <>
              {plan.soil && (
                <div className="card" style={{ fontSize: 'var(--text-sm)' }}>
                  <strong>Soil</strong>
                  {plan.soil.ph && <div>pH {plan.soil.ph.value}: <strong>{plan.soil.ph.status}</strong> — {plan.soil.ph.advice}</div>}
                  {plan.soil.crop_soil_preference && <div>{plan.crop} prefers: {plan.soil.crop_soil_preference}</div>}
                  {plan.soil.soil_type_given && <div>Your soil: {plan.soil.soil_type_given}</div>}
                </div>
              )}
              {plan.by_problem.map((b) => (
                <div key={b.problem} className="card">
                  <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700 }}>
                    {b.problem} on {plan.crop}: {b.registered_options_found} registered product(s)
                  </h3>
                  <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', margin: '4px 0 8px' }}>
                    Showing {b.options.length}: cross-checked doses first, then A–Z. This is not a ranking; use one product.
                  </p>
                  {b.options.length ? <OptionTable options={b.options} tankLitres={plan.tank_litres} />
                    : <p style={{ fontSize: 'var(--text-sm)' }}>No registered product found for this on {plan.crop}. Check the spelling, or ask your KVK.</p>}
                </div>
              ))}
              {plan.registered_ready_mixes_covering_several?.length > 0 && (
                <div className="card">
                  <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700 }}>One registered product for several problems</h3>
                  <OptionTable options={plan.registered_ready_mixes_covering_several} tankLitres={plan.tank_litres} />
                </div>
              )}
              <div className="card" style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                <div style={{ display: 'flex', gap: 6, alignItems: 'center', fontWeight: 700 }}><FiDroplet /> How to use these numbers</div>
                <ul style={{ paddingLeft: 18, marginTop: 4 }}>
                  <li>The per-tank amount assumes the label's minimum spray water per acre. If you use more water, fill more tanks; the total per acre stays the same.</li>
                  {plan.rules.map((r) => <li key={r}>{r}</li>)}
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
            <RiTestTubeLine style={{ color: 'var(--primary-500)' }} /> Can I mix these?
          </h2>
          <ListInput id="product" label="Products (active ingredient on the label)" items={products} setItems={setProducts}
            max={5} placeholder={['e.g. Mancozeb 75% WP', 'e.g. Imidacloprid 17.8% SL', 'e.g. sticker / urea']} />
          <div className="input-group">
            <label className="input-label" htmlFor="mix-crop">Crop (optional)</label>
            <select id="mix-crop" className="input" value={mixCrop} onChange={(e) => setMixCrop(e.target.value)}>
              <option value="">—</option>
              {crops.map((c) => <option key={c} value={c}>{c[0].toUpperCase() + c.slice(1)}</option>)}
            </select>
          </div>
          <button type="submit" className="btn btn-primary" disabled={mixing}>
            {mixing ? <span className="spinner" /> : 'Check the mix'}
          </button>
        </form>

        <div>
          {mix ? (
            <div className="card" style={{ border: `1px solid ${verdictStyle.color}`, display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <h3 style={{ color: verdictStyle.color, fontWeight: 800, display: 'flex', gap: 8, alignItems: 'center' }}>
                {verdictStyle.icon} {mix.verdict}
              </h3>
              <ul style={{ paddingLeft: 18, fontSize: 'var(--text-sm)', display: 'flex', flexDirection: 'column', gap: 4 }}>
                {mix.findings.map((f, i) => (
                  <li key={i}><strong>{f.verdict}:</strong> {f.reason} <em style={{ color: 'var(--text-tertiary)' }}>({f.source})</em></li>
                ))}
              </ul>
              {mix.ready_mixes?.length > 0 && (
                <div style={{ fontSize: 'var(--text-sm)' }}>
                  <strong>Registered ready-mix products with these actives:</strong>
                  <ul style={{ paddingLeft: 18 }}>
                    {mix.ready_mixes.map((r) => <li key={`${r.product}-${r.crop}`}>{r.product} — {r.crop} (p. {r.source_page})</li>)}
                  </ul>
                </div>
              )}
              <div style={{ fontSize: 'var(--text-sm)' }}>
                <strong>Mixing order:</strong>{' '}
                {mix.mixing_order.your_products_in_order.length > 0 && <>{mix.mixing_order.your_products_in_order.join(' → ')}. </>}
                {mix.mixing_order.general_order}. {mix.mixing_order.note}
              </div>
              <div style={{ fontSize: 'var(--text-sm)' }}>
                <strong>Jar test first:</strong>
                <ol style={{ paddingLeft: 18 }}>{mix.jar_test.map((s) => <li key={s}>{s}</li>)}</ol>
              </div>
              <ul style={{ paddingLeft: 18, fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                {mix.general_rules.map((r) => <li key={r}>{r}</li>)}
              </ul>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>
                Sources: {mix.sources.map((s) => `${s.title}${s.pages ? ` (pp. ${s.pages})` : ''}${s.edition ? ` (as on ${s.edition})` : ''}`).join('; ')}.
                No mix is ever 100% safe: the labels and a jar test decide.
              </div>
            </div>
          ) : (
            <div className="card" style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
              Type two to five products you want to spray together (the active ingredient printed on each label,
              or "urea" / "sticker"). AgriMind checks banned status, registration on your crop, known bad
              combinations and the official compatibility table, and tells you the mixing order and the jar test.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
