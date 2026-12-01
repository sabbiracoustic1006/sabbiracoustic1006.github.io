# Section 5 of the article "LLM methods with my own CUDA kernels": GRPO for a coding model.
# make_llm_post.py runs this file and gives it the helpers: LAB, code, figure, line_chart, kpis, pct, smooth, c_function.
import json
import os

BEFORE_AFTER = '''# before training: answers "are all items unique?", the opposite question   -> 0 of 3 tests
def test_duplicate(arr):
    return len(arr) == len(set(arr))

# after 80 GRPO steps                                                        -> 3 of 3 tests
def test_duplicate(arr):
    return len(arr) != len(set(arr))'''


def section_grpo():
    path = os.path.join(LAB, "rl_coding", "results", "grpo_coding.json")
    if not os.path.exists(path):
        return ""
    g = json.load(open(path))
    cfg, held = g["config"], g["held_out"]
    before, after, pair = held["before"], held["after"], held["paired_step80_vs_step0"]
    kernel = c_function("rl_coding/kernels/grpo.cu", "grpo_loss_kernel")
    reward = smooth([s["mean_reward"] for s in g["steps"]], 10)
    passed = smooth([s["pass_rate"] for s in g["steps"]], 10)
    evals = [(e["step"], 100 * e["pass@1"]) for e in held["all_evals"]]
    hours = g["total_seconds"] / 3600
    second_pass = round(g["training_curve_summary"]["steps_per_epoch_over_train_prompts"])
    return f'''
<section id="grpo">
<h2>5. GRPO: train a coding model with rewards from a sandbox</h2>
<p><b>Idea.</b> No labels and no better model to copy. For each coding problem the model writes {cfg["group_size"]} answers.
A sandbox runs each answer against the tests of the problem. The reward is the share of tests that pass. GRPO then compares
each answer with the mean of its own group: better than the group means "do this more", worse means "do this less".</p>
<p><code>A = (reward − group mean) / (group std + ε)</code> for each answer. Then for each token of the answer:
<code>ratio = p_new / p_old</code> and <code>loss = −min(ratio · A, clip(ratio, 0.8, 1.2) · A) + β · KL(start model)</code>.
The clip stops one lucky answer from moving the model too far in one step.</p>
{code(kernel, "kernels/grpo.cu: the clipped loss and its gradient, one thread per token")}
<p><b>Test.</b> MBPP, short Python problems with 3 tests each. The prompt shows the task and only 1 of the 3 tests, so an answer
that hard-codes the visible test gets a reward of 1/3. Training uses {g["n_train_prompts"]} problems. Each step samples
{cfg["group_size"]} answers for {cfg["prompts_per_step"]} problems, and the sandbox runs each answer in its own process with
time, memory and output limits. {cfg["steps"]} steps train a LoRA path (rank {cfg["lora_r"]}) on Qwen2.5-3B. This run used a
T4 GPU and took {hours:.1f} hours. The score below is on {after["n"]} held-out problems, one greedy answer each.</p>
{kpis([("held-out solved, before", pct(before["pass@1"])), ("held-out solved, after", pct(after["pass@1"])),
       ("problems fixed / broken", f'{pair["fixed"]} / {pair["broken"]}'), ("training steps", str(cfg["steps"]))])}
{figure(line_chart([("mean reward", reward, "ch-key"), ("answers that pass all tests", passed, "ch-ink")],
                   "training step", "sampled answers on training problems (mean of 10 steps)", y_min=0.5, y_max=0.9),
        f"The reward during training. From step {second_pass} the model sees the training problems a second time.")}
{figure(line_chart([("", evals, "ch-key")], "training step", "held-out problems solved (%)", y_min=50, y_max=62, y_fmt="{:.1f}"),
        f'Held-out problems: {before["n_passed"]} of {before["n"]} solved before, {after["n_passed"]} after.')}
{code(BEFORE_AFTER, "One held-out problem (MBPP 19: does the array contain a duplicate?), answer.py")}
<ul class="post-points">
<li><b>The gain is real for this run.</b> Training fixed {pair["fixed"]} held-out problems and broke {pair["broken"]}
(paired test, p = {pair["exact_mcnemar_p"]}). It is one run with one seed.</li>
<li><b>A part of the gain is benchmark habit.</b> 3 of the {pair["fixed"]} fixes are fixed output strings that MBPP expects.
The prompt format is my own, so this score does not compare with published MBPP scores.</li>
<li><b>The sandbox is simple.</b> A separate process with limits and a user with no rights. It is not a container.</li>
</ul>
</section>'''
