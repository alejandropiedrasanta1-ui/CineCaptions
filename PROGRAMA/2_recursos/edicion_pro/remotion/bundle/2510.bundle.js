"use strict";
(Array.isArray(self["webpackChunkcinecaptions_pro_remotion"]) ? self["webpackChunkcinecaptions_pro_remotion"] : (self["webpackChunkcinecaptions_pro_remotion"] = [])).push([[2510],{

/***/ 2510
(__unused_webpack___webpack_module__, __webpack_exports__, __webpack_require__) {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   tint: () => (/* binding */ tint),
/* harmony export */   tintSchema: () => (/* binding */ tintSchema)
/* harmony export */ });
/* harmony import */ var _index_8p04sssx_mjs__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(6359);
/* harmony import */ var _index_jax6y7mf_mjs__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(2640);
/* harmony import */ var _index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(6787);
/* harmony import */ var _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__ = __webpack_require__(8197);
/* harmony import */ var _index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__ = __webpack_require__(4075);
/* harmony import */ var remotion__WEBPACK_IMPORTED_MODULE_5__ = __webpack_require__(3947);






// src/tint.ts

var { createEffect } = remotion__WEBPACK_IMPORTED_MODULE_5__.Internals;
var DEFAULT_AMOUNT = 0.5;
var tintSchema = {
  color: {
    type: "color",
    default: undefined,
    description: "Color"
  },
  amount: {
    type: "number",
    min: 0,
    max: 1,
    step: 0.01,
    default: DEFAULT_AMOUNT,
    description: "Amount",
    hiddenFromList: false
  }
};
var resolve = (p) => ({
  color: p.color,
  amount: p.amount ?? DEFAULT_AMOUNT
});
var validateTintParams = (params) => {
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__/* .assertEffectParamsObject */ .db)(params, "Tint");
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__/* .assertRequiredColor */ .b3)(params.color, "color");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.amount, "amount");
  if (params.amount !== undefined) {
    (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .validateUnitInterval */ .yk)(params.amount, "amount");
  }
};
var colorContext = null;
var cachedColor = null;
var shaderImplementations = (0,_index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__/* .createColorMatrixImplementations */ .O)("tint", (params) => {
  if (!colorContext) {
    const colorCanvas = document.createElement("canvas");
    colorCanvas.width = 1;
    colorCanvas.height = 1;
    colorContext = colorCanvas.getContext("2d", { willReadFrequently: true });
    if (!colorContext)
      throw new Error("Failed to acquire 2D context for color parsing");
  }
  if (cachedColor?.key !== params.color)
    cachedColor = {
      key: params.color,
      value: (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .parseColorRgba */ .zp)(colorContext, params.color)
    };
  const color = cachedColor.value;
  const amount = (params.amount ?? DEFAULT_AMOUNT) * color[3] / 255;
  return new Float32Array([
    1 - amount,
    0,
    0,
    color[0] / 255 * amount,
    0,
    1 - amount,
    0,
    color[1] / 255 * amount,
    0,
    0,
    1 - amount,
    color[2] / 255 * amount,
    0,
    0,
    0,
    0
  ]);
});
var tint = createEffect({
  type: "dev.remotion.effects.tint",
  label: "tint()",
  documentationLink: "https://www.remotion.dev/docs/effects/tint",
  calculateKey: (params) => {
    const r = resolve(params);
    return `tint-${r.color}-${r.amount}`;
  },
  implementations: {
    ...shaderImplementations,
    "2d": remotion__WEBPACK_IMPORTED_MODULE_5__.Internals.createEffectImplementation({
      setup: () => null,
      apply: ({ source, target, width, height, params }) => {
        const ctx = target.getContext("2d");
        if (!ctx) {
          throw new Error("Failed to acquire 2D context for tint effect. The canvas may have been assigned a different context type.");
        }
        const r = resolve(params);
        const amount = Math.max(0, Math.min(1, r.amount));
        ctx.clearRect(0, 0, width, height);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = "source-over";
        ctx.drawImage(source, 0, 0, width, height);
        ctx.globalAlpha = amount;
        ctx.globalCompositeOperation = "source-atop";
        ctx.fillStyle = r.color;
        ctx.fillRect(0, 0, width, height);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = "source-over";
      },
      cleanup: () => {
        return;
      }
    })
  },
  schema: tintSchema,
  validateParams: validateTintParams
});



/***/ }

}]);
//# sourceMappingURL=2510.bundle.js.map